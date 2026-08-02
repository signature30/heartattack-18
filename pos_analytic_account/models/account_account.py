# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class AccountAccount(models.Model):
    _inherit = 'account.account'

    pos_analytic_account = fields.Boolean(
        string='Pos Analytic Account',
    )
    