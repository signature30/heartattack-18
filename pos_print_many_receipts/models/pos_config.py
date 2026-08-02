# -*- coding: utf-8 -*-
""" init object """
from odoo import fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    allow_print_receipt_per_order = fields.Boolean()
    number_receipt_printing = fields.Integer(default=1, required=False, )
