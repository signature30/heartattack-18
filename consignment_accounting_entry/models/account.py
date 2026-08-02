from odoo import models, fields, api, _

class Account(models.Model):
    _inherit = 'account.account'

    is_consignment = fields.Boolean('Consignment Account to close')
