# -*- coding: utf-8 -*-
""" init object """
from odoo import fields, models


class NameModel(models.TransientModel):
    _inherit = 'res.config.settings'

    allow_print_receipt_per_order = fields.Boolean(related='pos_config_id.allow_print_receipt_per_order', readonly=False)
    number_receipt_printing = fields.Integer(related='pos_config_id.number_receipt_printing', readonly=False, )
