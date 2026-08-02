from odoo import models, fields, api, _

class ResPartner(models.Model):
    _inherit = 'res.partner'

    display_name = fields.Char(
        store=True,
    )