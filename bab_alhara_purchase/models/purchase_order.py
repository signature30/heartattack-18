from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    @api.depends('product_qty', 'product_uom', 'company_id', 'order_id.partner_id', 'order_id.picking_type_id')
    def _compute_price_unit_and_date_planned_and_name(self):
        super(PurchaseOrderLine, self)._compute_price_unit_and_date_planned_and_name()

        for rec in self:
            if rec.product_id and rec.partner_id and rec.picking_type_id:
                if rec.partner_id in self.env.user.sudo().company_ids.mapped('partner_id'):
                    company_id = self.env['res.company'].search([('partner_id', '=', rec.partner_id.id)], limit=1)
                    if company_id:
                        standard_price = rec.product_id.with_company(company_id).standard_price
                        rec.price_unit = standard_price + (standard_price * rec.order_id.picking_type_id.purchase_percentage )
                
