# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # All delivery_balance customizations removed
    # Standard balance column behavior restored
