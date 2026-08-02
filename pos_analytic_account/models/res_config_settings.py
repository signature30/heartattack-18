# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    pos_analytic_distribution_id = fields.Many2one(
        'account.analytic.account',
        string='Default Analytic Account for POS',
        related='pos_config_id.analytic_distribution_id',
        readonly=False,
    )

class PosConfig(models.Model):
    _inherit = 'pos.config'

    analytic_distribution_id = fields.Many2one(
        'account.analytic.account',
        string='Analytic Distribution',
        help='Analytic account used by this POS configuration',
    )