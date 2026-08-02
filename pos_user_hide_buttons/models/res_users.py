# -*- coding: utf-8 -*-
""" init object """
from odoo import fields, models, api, _ ,tools, SUPERUSER_ID
from odoo.exceptions import ValidationError,UserError
from datetime import datetime , date ,timedelta
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT as DTF
from odoo.tools import DEFAULT_SERVER_DATE_FORMAT as DF
from dateutil.relativedelta import relativedelta
from odoo.fields import Datetime as fieldsDatetime
import calendar
from odoo import http
from odoo.http import request
from odoo import tools

import logging

LOGGER = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    hide_pos_orders = fields.Boolean(default=False)
    hide_pos_refund = fields.Boolean(default=False)
    hide_pos_discount = fields.Boolean(default=False)
    hide_pos_cash_in_out = fields.Boolean(default=False,string="Hide Pos Cash In/Out")
    hide_pos_daily_sale = fields.Boolean(default=False)
    hide_closing_register_details = fields.Boolean(default=False)


    @api.model
    def _load_pos_data_fields(self, config_id):
        lis = super()._load_pos_data_fields(config_id)
        lis += ['hide_pos_orders', 'hide_pos_refund', 'hide_pos_discount',
                'hide_pos_cash_in_out', 'hide_pos_daily_sale', 'hide_closing_register_details']
        return lis


