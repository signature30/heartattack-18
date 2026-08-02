from odoo import models, fields, api, _

class ProductCategory(models.Model):
    _inherit = 'product.category'

    partner_id = fields.Many2one('res.partner')
