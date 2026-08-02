from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_consignment = fields.Boolean(string="Consignment Vendor", help="Check if this partner is a consignment party.")
