from odoo import models, fields, _, api


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'


    use_in_rfq = fields.Boolean(
        string='Use in RFQ',
        default=False,
    )
    
