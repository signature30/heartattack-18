# -*- coding: utf-8 -*-
""" init object """
from odoo import fields, models


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    show_in_kanban = fields.Boolean(compute='compute_show_in_kanban',search='_search_show_in_kanban')

    def compute_show_in_kanban(self):
        journals = self.env.user.available_dashboard_journal_ids
        for rec in self:
            if not journals:
                rec.show_in_kanban = True
            else:
                if rec in journals:
                    rec.show_in_kanban = True
                else:
                    rec.show_in_kanban = False

    def _search_show_in_kanban(self, operator, value):
        if (operator, value) in [('=', True), ('!=', False)]:
            if self.env.user.available_dashboard_journal_ids:
                return [('id', 'in', self.env.user.available_dashboard_journal_ids.ids)]
            else:
                return []
        else:
            if self.env.user.available_dashboard_journal_ids:
                return [('id', 'not in', self.env.user.available_dashboard_journal_ids.ids)]
            else:
                return []

