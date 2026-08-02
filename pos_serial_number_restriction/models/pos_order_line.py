from odoo import api, models


class PosOrderLine(models.Model):
    _inherit = 'pos.order.line'

    @api.model
    def get_existing_lots(self, company_id, product_id):
        available_lots = super().get_existing_lots(company_id, product_id)

        # Find serial names already used in paid orders in any currently open session.
        # Open sessions have not yet created pickings, so quants are not decremented yet —
        # these are the only orders that need extra filtering (closed sessions already
        # have quants at 0, which the base method handles via the stock.quant filter).
        used_lot_names = set(
            self.env['pos.pack.operation.lot'].sudo().search([
                ('product_id', '=', product_id),
                ('pos_order_line_id.order_id.state', 'in', ['paid', 'done', 'invoiced']),
                ('pos_order_line_id.order_id.session_id.state', '=', 'opened'),
            ]).mapped('lot_name')
        )

        if not used_lot_names:
            return available_lots

        return [lot for lot in available_lots if lot['name'] not in used_lot_names]
