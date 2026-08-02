from odoo import models, fields

class GatePrintPrinter(models.Model):
    _name = "gate.print.printer"
    _description = "Gate Print Printer"
    _rec_name = "name"

    name = fields.Char(required=True)
    cups_queue = fields.Char(
        required=True,
        help="Must match the CUPS queue name exactly (lpstat -p). Example: kitchen_1"
    )
    printer_type = fields.Selection(
        [
            ("kitchen", "Kitchen"),
            ("prep", "Prep"),
            ("receipt", "Receipt"),
            ("other", "Other"),
        ],
        default="kitchen",
        required=True,
    )
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )
