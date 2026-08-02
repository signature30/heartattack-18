from odoo import models


class StockInventory(models.Model):
    _inherit = 'stock.inventory'

    def _get_inventory_lines_values(self):
        vals_list = super()._get_inventory_lines_values()
        self._set_consignment_vendor_owner(vals_list)
        return vals_list

    def _get_exhausted_inventory_lines_vals(self, non_exhausted_set):
        vals_list = super()._get_exhausted_inventory_lines_vals(non_exhausted_set)
        self._set_consignment_vendor_owner(vals_list)
        return vals_list

    def _set_consignment_vendor_owner(self, vals_list):
        """Default the line owner to the product category's consignment vendor,
        mirroring stock.move._onchange_product_id in consignment_accounting_entry.
        """
        product_ids = {vals['product_id'] for vals in vals_list if vals.get('product_id')}
        vendor_by_product = {
            product.id: product.categ_id.partner_id.id
            for product in self.env['product.product'].browse(product_ids)
            if product.categ_id.partner_id
        }
        for vals in vals_list:
            vendor_id = vendor_by_product.get(vals.get('product_id'))
            if vendor_id and not vals.get('partner_id'):
                vals['partner_id'] = vendor_id

    def post_inventory(self):
        res = super().post_inventory()
        for line in self.line_ids:
            vendor = line.product_id.categ_id.partner_id
            if not vendor:
                continue
            quants = self.env['stock.quant']._gather(
                line.product_id, line.location_id, lot_id=line.prod_lot_id,
                package_id=line.package_id, owner_id=None, strict=True)
            quants.filtered(lambda q: not q.owner_id).write({'owner_id': vendor.id})
        return res
