from odoo import fields, models


class StockTrackConfirmation(models.TransientModel):
    _inherit = 'stock.track.confirmation'

    inventory_id = fields.Many2one('stock.inventory')

    def action_confirm(self):
        res = super().action_confirm()
        for wizard in self.filtered('inventory_id'):
            inventory = wizard.inventory_id
            # The user acknowledged the "tracked without lot" warning: bypass the
            # same gate a second time so post_inventory() doesn't silently drop it.
            inventory.with_context(set_inventory_quantity_auto_apply=True)._action_done()
            inventory.line_ids.set_product_cost()
            inventory.line_ids._check_company()
            inventory._check_company()
        return res
