from odoo import models, fields, api, _
from odoo.exceptions import UserError


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'


    purchase_percentage = fields.Float(
        string='Purchase Percentage',
        default=10.0,
    )

    