from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ResUsers(models.Model):
    _inherit = 'res.users'


    default_vendor_id = fields.Many2one(
        comodel_name='res.partner',
        string='Default Vendor',
        help='Default vendor to use when creating RFQs from stock inventory adjustments.'
    )


    default_operation_growth_rate_ids = fields.Many2many(
        comodel_name='stock.picking.type',
        string='Operation Type Growth Rate',
        domain=[('code', '=', 'incoming')],
    )

    default_operation_type_id = fields.Many2one(
        comodel_name='stock.picking.type',
        string='Default Operation Type',
        help='Default operation type to use when creating RFQs from stock inventory adjustments.',
        domain="[('code', '=', 'incoming'), ('id', 'in', default_operation_growth_rate_ids)]",
    )

    default_warehouse_id = fields.Many2one(
        comodel_name='stock.warehouse',
        string='Default Warehouse'
    )

    @api.onchange('default_operation_growth_rate_ids')
    def _onchange_default_operation_growth_rate_ids(self):
        for rec in self:
            rec.default_operation_type_id = False

    def write(self, vals):
        res = super(ResUsers, self).write(vals)
        if 'default_warehouse_id' in vals:
            rule_stock_inventory_warehouse = self.env.ref('rfq_creation.rule_stock_inventory_warehouse')
            if rule_stock_inventory_warehouse:
                rule_stock_inventory_warehouse.active = False
                rule_stock_inventory_warehouse.active = True
        return res
           
        
    



    