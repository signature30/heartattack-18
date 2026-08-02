# -*- coding: utf-8 -*-

from odoo import models, api

from .pos_order import _business_date


class AccountPayment(models.Model):
    _inherit = "account.payment"

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            session = self.env['pos.session'].browse(vals.get('pos_session_id'))
            if session.start_at:
                # Set before the caller posts this payment (_create_combine_account_payment /
                # _create_split_account_payment call action_post() right after create()), so the
                # move's date/sequence are correct from the start and no reconciliation is ever touched.
                vals['date'] = _business_date(session, session.start_at)
        return super().create(vals_list)
