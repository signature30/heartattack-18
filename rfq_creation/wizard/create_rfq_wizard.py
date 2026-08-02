from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError
from dateutil.relativedelta import relativedelta
from datetime import datetime, timedelta
import pytz

class CreateRfqWizard(models.TransientModel):
    _name = 'create.rfq.wizard'


    start_date = fields.Date(
        string='Start Date',
        required=True
    )

    stock_inventory_ids = fields.Many2many(
        comodel_name='stock.inventory',
        string='Stock Inventories',
    )




    def _action_generate_origin(self):
        name = ' - '.join(self.stock_inventory_ids.mapped('sequence'))
        return name

    
    
    def _preparte_product_data(self, move_ids):
        product_data = {}
        for move in move_ids:
             if move.product_id.is_storable:
                    if move.product_id.id not in product_data:
                        product_data[move.product_id.id] = {
                            'product_id': move.product_id.id,
                            'quantity': 0.0,
                            'growth_rate': move.product_id.growth_rate_ids.filtered(lambda r: r.operation_type_id.id == self.env.user.default_operation_type_id.id).rate if move.product_id.growth_rate_ids else 0.0,
                        }
                    product_data[move.product_id.id]['quantity'] += move.quantity
        return product_data

    
    
    def _calculte_qty_with_growth_rate(self, quantity, growth_rate, quantity_adjustement):
        if not growth_rate:
            qty_with_growth =  quantity - quantity_adjustement
        qty_with_growth = quantity + (quantity * growth_rate) - quantity_adjustement
        return qty_with_growth if qty_with_growth > 0 else 0.0
    

    
    
    def action_create_rfq(self):
        if not self.env.user.default_vendor_id:
            raise ValidationError(
                _('This user does not have a default vendor'))

        if not self.env.user.default_operation_type_id:
            raise ValidationError(
                _('This user does not have a default operation type'))

        purchase_id = self.env['purchase.order'].sudo().create({
            'partner_id': self.env.user.default_vendor_id.id,
            'picking_type_id': self.env.user.default_operation_type_id.id,
            'origin': self._action_generate_origin(),
            'date_order': fields.Datetime.now(),
        })

        
        for line in self.stock_inventory_ids:
            if line.state != 'done':
                raise UserError(
                    _('You can only create a Request for Quotation from a inventory with status Done.'))

            if line.rfq_id and line.rfq_id.state != 'cancel':
                raise UserError(
                    _('This inventory already has a Request for Quotation'))
            else:
                line.rfq_id = purchase_id.sudo().id
            
            cairo_tz = pytz.timezone(self.env.user.tz or 'Africa/Cairo')


# Build the local Cairo datetimes (naive → localized)
            start_naive = datetime.combine(
                self.start_date, datetime.min.time()).replace(hour=9, minute=0)
            end_naive = datetime.combine(
                self.start_date + relativedelta(days=1), datetime.min.time()).replace(hour=4, minute=0)

            # Localize to Cairo time
            start_local = cairo_tz.localize(start_naive)
            end_local = cairo_tz.localize(end_naive)

            # Convert to UTC
            start_utc = start_local.astimezone(pytz.utc)
            end_utc = end_local.astimezone(pytz.utc)



            picking_ids = self.env['stock.picking'].sudo().search([
                ('state', '=', 'done'),
                ('scheduled_date', '>=', start_utc),
                ('scheduled_date', '<=', end_utc),
                #('id', 'in', [11, 12, 13, 14]),
            ])
            if not picking_ids:
                raise UserError(
                    _('No stock pickings found for the selected operation type in %s' % start_utc.date()))
            move_ids = picking_ids.mapped('move_ids_without_package')
            product_data = self._preparte_product_data(move_ids)

            for line in line.line_ids:
                if not line.product_id.is_storable:
                    continue
                purchase_line_id = self.env['purchase.order.line'].sudo().create({
                    'order_id': purchase_id.id,
                    'product_id': line.product_id.id,
                    'name': line.product_id.name,
                    'product_qty': self._calculte_qty_with_growth_rate(
                        product_data.get(line.product_id.id)['quantity'],
                        product_data.get(line.product_id.id)['growth_rate'],
                        line.product_qty,
                    ),

                })

        return {
            'name': _('Requests for Quotation'),
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'type': 'ir.actions.act_window',
            'res_id': purchase_id.id,
        }
