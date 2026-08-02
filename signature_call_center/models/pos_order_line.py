# -*- coding: utf-8 -*-
from odoo import models, fields


class PosOrderLine(models.Model):
    _inherit = 'pos.order.line'

    is_delivery_fee = fields.Boolean(
        string='Is Delivery Fee',
        default=False,
        help='Indicates if this line is a delivery fee that should not be recalculated'
    )

    is_transferred_line = fields.Boolean(
        string='Is Transferred Line',
        default=False,
        help='Indicates if this line was transferred from call center with locked price'
    )
