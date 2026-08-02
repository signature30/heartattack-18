from odoo import _, api, fields, models


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    partner_id = fields.Many2one(
        'res.partner',
        string='Default Partner',
    )

    custom_picking_type_id = fields.Many2one(
        'stock.picking.type',
        string='Delivery Picking',
        domain="[('code', '=', 'outgoing')]",
    )

