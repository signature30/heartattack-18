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
    pos_categ_id = fields.Many2one("pos.category", string="POS Category")

    # Target
    printer_id = fields.Many2one("gate.print.printer", required=True)
