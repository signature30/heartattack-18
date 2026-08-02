# -*- coding: utf-8 -*-
from odoo import models, api, fields, _
from odoo.exceptions import ValidationError

class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    track_quantity_change = fields.Boolean(
        string="Track Quantity Change",
        help="If checked, any change in done quantities in related pickings will be logged in chatter."
    )

class StockMoveLine(models.Model):
    _inherit = 'stock.move'

    def write(self, vals):
        if vals.get('quantity',False):
            if self.picking_type_id.track_quantity_change:
                for line in self:
                    if line.picking_id:
                        old_qty = line.quantity
                        new_qty = vals['quantity']
                        if old_qty != new_qty:
                            line.picking_id.message_post(
                                body=_("Quantity changed for (%s): %.2f → %.2f") % (
                                    line.product_id.display_name, old_qty, new_qty)
                            )
        return super().write(vals)