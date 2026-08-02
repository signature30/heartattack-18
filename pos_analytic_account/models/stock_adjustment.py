from odoo import models, fields, api, _
from odoo.exceptions import UserError

class NamaModel(models.Model):
    _inherit = 'stock.inventory'


    applay_analytic_account = fields.Boolean(string="Apply Analytic Account", default=True)