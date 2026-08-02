from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):

    _inherit = "sale.order"


    is_inter_company_transaction = fields.Boolean(
        default=False,
    )


class SaleOrderLine(models.Model):

    _inherit = "sale.order.line"

    qty_on_hand = fields.Float(
        string="On Hand Qty",
        readonly=True,
        compute="_compute_qty_on_hand",
    )

    def _compute_qty_on_hand(self):
        for line in self:
            purchase_order = self.env['purchase.order'].sudo().search([('name', '=', line.order_id.client_order_ref)], limit=1)
            qty_on_hand = self.env['stock.quant'].sudo().search([
                ('product_id', '=', line.product_id.id),
                ('location_id', 'child_of', purchase_order.picking_type_id.default_location_dest_id.id)
            ], limit=1)
            line.qty_on_hand = qty_on_hand.quantity if qty_on_hand else 0.0