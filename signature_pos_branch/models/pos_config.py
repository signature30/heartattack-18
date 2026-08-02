# -*- coding: utf-8 -*-
from odoo import models, fields

class PosConfig(models.Model):
    _inherit = 'pos.config'

    branch_id = fields.Many2one(
        'pos.branch',
        string='Branch',
        help='Branch associated with this Point of Sale'
    )


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    branch_id = fields.Many2one(related='pos_config_id.branch_id', readonly=False)
