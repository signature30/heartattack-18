from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import timedelta
from odoo.tools import float_compare, float_is_zero


class StockScrap(models.Model):
    _name = 'stock.scrap'
    _inherit = ['stock.scrap', 'mail.thread', 'mail.activity.mixin']


    state = fields.Selection(
        selection_add=[
            ('factory_manager', 'Factory Manager'),
            ('accounting', 'Accounting'),
            ('refuse','Refuse')
        ],
        ondelete={'accounting': 'set default',
                  'factory_manager': 'set default', 'refuse': 'set default'},
        string='Status', 
        default="draft", 
        readonly=True,
        tracking=True
    )

    def action_confirm(self):
        for rec in self:
            rec.state = 'factory_manager'

    def action_approve_factory_manager(self):
        for rec in self:
            user_ids = self.env['res.users'].sudo().search([('scrap_notification','=',True)])
            activity = self.env['mail.activity'].sudo()
            for user_id in user_ids:
                values = {
                    'res_model': 'res.partner',
                    'res_model_id': self.env.ref('stock.model_stock_scrap').id,
                    'res_id': rec.id,
                    'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                    'user_id': user_id.id,
                    'summary': 'Please check this scrap request',
                    'date_deadline': fields.Date.today() + timedelta(days=1)
                }
                activity.create(values)
            rec.state = 'accounting'
    
    def action_approve_accounting(self):
        self.ensure_one()
        if float_is_zero(self.scrap_qty, precision_rounding=self.product_uom_id.rounding):
            raise UserError(_('You can only enter positive quantities.'))
        if self.check_available_qty():
            return self.do_scrap()
        else:
            ctx = dict(self.env.context)
            ctx.update({
                'default_product_id': self.product_id.id,
                'default_location_id': self.location_id.id,
                'default_scrap_id': self.id,
                'default_quantity': self.product_uom_id._compute_quantity(self.scrap_qty, self.product_id.uom_id),
                'default_product_uom_name': self.product_id.uom_name
            })
            return {
                'name': _('%(product)s: Insufficient Quantity To Scrap', product=self.product_id.display_name),
                'view_mode': 'form',
                'res_model': 'stock.warn.insufficient.qty.scrap',
                'view_id': self.env.ref('stock.stock_warn_insufficient_qty_scrap_form_view').id,
                'type': 'ir.actions.act_window',
                'context': ctx,
                'target': 'new'
            }
    
    def action_refuse(self):
        for rec in self:
            rec.state = 'refuse'

    