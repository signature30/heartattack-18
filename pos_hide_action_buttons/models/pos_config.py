# -*- coding: utf-8 -*-
""" init object """
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError,UserError

import logging

_logger = logging.getLogger(__name__)


class PosConfig(models.Model):
    _inherit = 'pos.config'

    hide_customer = fields.Boolean(default=False)
    hide_kitchen_note = fields.Boolean(default=False)
    hide_quotation_order = fields.Boolean(default=False)
    hide_e_wallet = fields.Boolean(default=False)
    hide_reward = fields.Boolean(default=False)
    hide_enter_code = fields.Boolean(default=False)
    hide_split = fields.Boolean(default=False)
    hide_order_type = fields.Boolean(default=False)
    hide_discount = fields.Boolean(default=False)
    hide_bill = fields.Boolean(default=False)
    hide_guests = fields.Boolean(default=False)
    hide_edit_order_name = fields.Boolean(default=False)
    hide_customer_note = fields.Boolean(default=False)
    hide_pricelist = fields.Boolean(default=False)
    hide_refund = fields.Boolean(default=False)
    hide_tax = fields.Boolean(default=False)
    hide_details = fields.Boolean(default=False)
    hide_invoice = fields.Boolean(default=False)
    hide_print_receipt = fields.Boolean(default=False)
    hide_sign = fields.Boolean(default=False, string="Hide +/- Button")
    hide_cancel = fields.Boolean(default=False, string="Hide Cancel Button")