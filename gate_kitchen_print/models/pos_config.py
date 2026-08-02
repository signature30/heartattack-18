from odoo import models, fields


class PosConfig(models.Model):
    _inherit = "pos.config"

    gate_preparation_printer_ids = fields.Many2many(
        "gate.print.printer",
        "pos_config_gate_prep_printer_rel",
        "config_id",
        "printer_id",
        string="Preparation Printers",
        domain="[('company_id', '=', company_id), ('printer_type', '=', 'prep'), ('active', '=', True)]",
        help="Preparation tickets for this POS will print only to these printers. Routing rules are ignored for preparation printers.",
    )


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    gate_preparation_printer_ids = fields.Many2many(
        related="pos_config_id.gate_preparation_printer_ids",
        readonly=False,
    )
