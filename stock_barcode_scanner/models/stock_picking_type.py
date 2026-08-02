from odoo import models, fields


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    allow_scan_barcode = fields.Boolean(
        string='Allow Barcode Scanner',
        help='When enabled, a Barcode Scanner button will appear on pickings of this type '
             '(only when the picking is not done or cancelled).',
    )
