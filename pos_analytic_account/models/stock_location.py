# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class StockLocation(models.Model):
    _inherit = 'stock.location'

    scrap_analytic_account_id = fields.Many2one(
        comodel_name='account.analytic.account',
        string='Scrap Analytic Account',
    )


    adjustement_analytic_account_id = fields.Many2one(
        comodel_name='account.analytic.account',
        string='Adjustement Analytic Account',
    )