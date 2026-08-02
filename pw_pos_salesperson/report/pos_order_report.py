# -*- coding: utf-8 -*-
from odoo import models, fields


class PosOrderReport(models.Model):
    _inherit = "report.pos.order"

    saleperson_id = fields.Many2one('hr.employee', string='Salesperson', readonly=True)
    # saleperson_id = fields.Many2one('res.users', string='Salesperson', readonly=True)

    def _select(self):
        return super(PosOrderReport, self)._select() + ',l.salesperson_id AS saleperson_id'

    def _group_by(self):
        return super(PosOrderReport, self)._group_by() + ',l.salesperson_id'
