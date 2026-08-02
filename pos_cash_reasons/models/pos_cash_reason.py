# -*- coding: utf-8 -*-

# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, api


class PosNote(models.Model):
    _name = 'pos.cash.model'
    _description = 'PoS Cash In/Out Reasons'
    _inherit = ['pos.load.mixin']
    _order = "sequence"

    name = fields.Char(required=True)
    sequence = fields.Integer('Sequence', default=1)
    type = fields.Selection([
        ('in', 'Cash In'),
        ('out', 'Cash Out')
    ], string="Type", required=True)

    pos_config_ids = fields.Many2many('pos.config','pos_cash_model_config_rel','reason_id','config_id',string="Allowed POS Configurations",help="Restrict this reason to specific POS configurations. If empty, the reason is not available for any POS.")

    account_id = fields.Many2one('account.account',string="Account",domain=[('deprecated', '=', False)],help="If set, this account will be used against the cash account defined in the POS journal instead of the default suspense account.")

    _sql_constraints = [('name_unique', 'unique (name)', "A cash in/out reason with this name already exists")]

    @api.model
    def _load_pos_data_domain(self, data):
        return []

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['name','sequence','type','pos_config_ids','account_id']
