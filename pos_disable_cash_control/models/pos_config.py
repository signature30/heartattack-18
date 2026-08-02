# -*- coding: utf-8 -*-
""" init object """
from odoo import fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    enable_cash_control = fields.Boolean(default=False)

