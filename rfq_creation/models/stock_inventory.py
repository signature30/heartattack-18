from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, timedelta

class StockInventory(models.Model):
    _inherit = 'stock.inventory'


    def _get_location_ids_domain(self):
        if self.env.user.default_warehouse_id:
            return [
                ('warehouse_id', '=', self.env.user.default_warehouse_id.id),
                ('usage', '=', 'internal')
            ]
        # Show all locations if no warehouse is set
        return [('usage', '=', 'internal')]

    location_ids = fields.Many2one(
        'stock.location',
        string='Locations',
        domain=lambda self: self._get_location_ids_domain(),
    )

    sequence = fields.Char(
        string='Sequence',
        readonly=True,
        default='/',
    )

    rfq_id = fields.Many2one(
        comodel_name='purchase.order',
        string='Request for Quotation',
        readonly=True,
        copy=False,
    )

    def action_confirm(self):
        res = super().action_confirm()
        for rec in self:
            if rec.sequence == '/':
                rec.sequence = self.env['ir.sequence'].next_by_code(
                    'stock.inventory.seq')
        return res



    def action_create_rfq(self):
        return {
            'name': _('Create RFQ'),
            'res_model': 'create.rfq.wizard',
            'view_mode': 'form',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'default_stock_inventory_ids': self.ids,
                'default_start_date': fields.Date.context_today(self) - timedelta(days=7),
            }
            
        }
        


    def get_rfq(self):
        for rec in self:
            if rec.rfq_id:
                return {
                    'name': _('Requests for Quotation'),
                    'res_model': 'purchase.order',
                    'view_mode': 'form',
                    'type': 'ir.actions.act_window',
                    'res_id': rec.rfq_id.id,
                }
