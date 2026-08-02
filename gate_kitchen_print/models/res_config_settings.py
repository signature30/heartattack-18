from odoo import models, fields

class ResCompany(models.Model):
    _inherit = "res.company"

    gate_print_url = fields.Char(
        string="Gate Print URL",
        default="https://print.customer.com/print",
        help="Your NPM-exposed Print API endpoint."
    )
    gate_print_token = fields.Char(
        string="Gate Print Token",
        help="Sent as X-Print-Token header to the Print API."
    )

class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    gate_print_url = fields.Char(related="company_id.gate_print_url", readonly=False)
    gate_print_token = fields.Char(related="company_id.gate_print_token", readonly=False)
