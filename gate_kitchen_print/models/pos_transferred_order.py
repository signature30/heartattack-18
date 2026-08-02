from odoo import models, fields


class PosTransferredOrder(models.Model):
    _inherit = "pos.transferred.order"

    kitchen_edit_delta = fields.Text(
        string="Kitchen Edit Delta",
        help="JSON payload of kitchen change sections for edit tickets.",
        copy=False,
    )
