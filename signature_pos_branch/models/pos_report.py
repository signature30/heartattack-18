# -*- coding: utf-8 -*-
from odoo import models, fields

class PosOrderReport(models.Model):
    _inherit = 'report.pos.order'

    branch_id = fields.Many2one(
        'pos.branch',
        string='Branch',
        readonly=True
    )

    def _select(self):
        return super()._select() + ", s.branch_id AS branch_id"
