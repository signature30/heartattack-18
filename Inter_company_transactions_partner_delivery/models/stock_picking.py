from odoo import api, models
from odoo.exceptions import ValidationError

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    @api.model_create_multi
    def create(self, vals_list):
        if not vals_list:
            return super().create(vals_list)

        for vals in vals_list:
            origin = vals.get('origin', False)

            if origin and ' - ' in origin:
                try:
                    purchase_name = origin.split(' - ')[1]
                    purchase = self.env['purchase.order'].search(
                        [('name', '=', purchase_name)], limit=1
                    )
                    if purchase and purchase.picking_type_id and purchase.picking_type_id.custom_picking_type_id:
                        vals['picking_type_id'] = purchase.picking_type_id.custom_picking_type_id.id
                        vals['location_id'] = purchase.picking_type_id.custom_picking_type_id.default_location_src_id.id
                        vals['location_dest_id'] = purchase.picking_type_id.custom_picking_type_id.default_location_dest_id.id
                except IndexError:
                    pass
            else:
                continue

        return super().create(vals_list)