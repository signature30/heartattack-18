# -*- coding: utf-8 -*-
from odoo import fields, models, api, _
from odoo.exceptions import ValidationError,UserError

import logging

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    @api.model
    def _load_pos_data_fields(self, config_id):
        result = super()._load_pos_data_fields(config_id)
        result.extend(['hide_customer','hide_kitchen_note','hide_quotation_order','hide_e_wallet','hide_reward','hide_enter_code','hide_split','hide_order_type','hide_discount','hide_bill','hide_guests','hide_edit_order_name','hide_customer_note','hide_pricelist','hide_refund','hide_tax','hide_details','hide_invoice','hide_print_receipt','hide_cancel','has_dinein_access'])
        return result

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
    hide_cancel = fields.Boolean(default=False)
    has_dinein_access = fields.Boolean(default=False)


class HrEmployeePublic(models.Model):
    _inherit = 'hr.employee.public'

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
    hide_cancel = fields.Boolean(default=False)
    has_dinein_access = fields.Boolean(default=False)
