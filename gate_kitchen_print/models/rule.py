from odoo import models, fields


class GatePrintRule(models.Model):
    _name = "gate.print.rule"
    _description = "Gate Print Routing Rule"
    _order = "sequence, id"

    name = fields.Char(required=True)
    sequence = fields.Integer(default=10)
    enabled = fields.Boolean(default=True)

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )

    # Matchers
    product_id = fields.Many2one("product.product", string="Product (Override)")
    # legacy single-category matcher kept for backward compatibility
    pos_categ_id = fields.Many2one("pos.category", string="POS Category (Legacy)")
    pos_categ_ids = fields.Many2many(
        "pos.category",
        "gate_print_rule_pos_category_rel",
        "rule_id",
        "categ_id",
        string="POS Categories",
        help="Leave empty to match any POS category. Includes parent category matching.",
    )
    pos_config_ids = fields.Many2many(
        "pos.config",
        "gate_print_rule_pos_config_rel",
        "rule_id",
        "config_id",
        string="POSes",
        help="Leave empty to apply this rule to all POS configurations in the company.",
    )

    # Target
    printer_id = fields.Many2one(
        "gate.print.printer",
        required=True,
        domain=[("printer_type", "=", "kitchen")],
    )
