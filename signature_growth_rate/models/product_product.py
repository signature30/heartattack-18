from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ProductProduct(models.Model):
    _inherit = 'product.product'


    growth_rate_ids = fields.One2many(
        comodel_name='growth.rate',
        inverse_name='product_id',
        string='Growth Rates',
        help='List of growth rates associated with this product.',
    )

    apply_growth_rate = fields.Boolean(
        string='Apply Growth Rate',
        help='Check this box to apply the growth rate to this product.',
        default=False,
    )

    