# -*- coding: utf-8 -*-
from odoo import api, fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    hide_pos_closing_details = fields.Boolean(compute='compute_hide_pos_closing_details')

    def compute_hide_pos_closing_details(self):
        for rec in self:
            rec.hide_pos_closing_details = self.env.user.has_group('pos_hide_closing_amounts.group_hide_pos_closing_details')

