# -*- coding: utf-8 -*-
""" init object """
from odoo import fields, models, api, _ ,tools, SUPERUSER_ID
from odoo.tools import plaintext2html
from odoo.exceptions import ValidationError,UserError, AccessError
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


class PosSession(models.Model):
    _inherit = 'pos.session'

    # def get_closing_control_data(self):
    #     self.ensure_one()
    #     orders = self.order_ids.filtered(lambda o: o.state == 'paid' or o.state == 'invoiced')
    #     payments = orders.payment_ids.filtered(lambda p: p.payment_method_id.type != "pay_later")
    #     pay_later_payments = orders.payment_ids - payments
    #     cash_payment_method_ids = self.payment_method_ids.filtered(lambda pm: pm.type == 'cash')
    #     default_cash_payment_method_id = cash_payment_method_ids[0] if cash_payment_method_ids else None
    #     total_default_cash_payment_amount = sum(payments.filtered(lambda p: p.payment_method_id == default_cash_payment_method_id).mapped('amount')) if default_cash_payment_method_id else 0
    #     other_payment_method_ids = self.payment_method_ids - default_cash_payment_method_id if default_cash_payment_method_id else self.payment_method_ids
    #     cash_in_count = 0
    #     cash_out_count = 0
    #     cash_in_out_list = []
    #     last_session = self.search([('config_id', '=', self.config_id.id), ('id', '!=', self.id)], limit=1)
    #     for cash_move in self.statement_line_ids.sorted('create_date'):
    #         if not cash_move.payment_ref:
    #             if cash_move.amount > 0:
    #                 cash_in_count += 1
    #                 name = f'Cash in {cash_in_count}'
    #             else:
    #                 cash_out_count += 1
    #                 name = f'Cash out {cash_out_count}'
    #             cash_in_out_list.append({
    #                 'name': cash_move.payment_ref if cash_move.payment_ref else name,
    #                 'amount': cash_move.amount
    #             })
    #
    #     cash_register_balance_end_real = last_session.cash_register_balance_end_real if not last_session.config_id.enable_cash_control else 0
    #     return {
    #         'orders_details': {
    #             'quantity': len(orders),
    #             'amount': sum(orders.mapped('amount_total'))
    #         },
    #         'payments_amount': sum(payments.mapped('amount')),
    #         'pay_later_amount': sum(pay_later_payments.mapped('amount')),
    #         'opening_notes': self.opening_notes,
    #         'default_cash_details': {
    #             'name': default_cash_payment_method_id.name,
    #             # 'amount': last_session.cash_register_balance_end_real
    #             # 'amount': self.cash_register_balance_start + total_default_cash_payment_amount,
    #             'amount': self.cash_register_balance_start + total_default_cash_payment_amount + sum(self.statement_line_ids.mapped('amount')),
    #             # 'opening': cash_register_balance_end_real + sum(self.statement_line_ids.mapped('amount')),
    #             # 'opening': self.cash_register_balance_start,
    #             'opening': self.cash_register_balance_start + sum(self.statement_line_ids.mapped('amount')),
    #             # 'opening': 0,
    #             'payment_amount': total_default_cash_payment_amount,
    #             'moves': cash_in_out_list,
    #             'id': default_cash_payment_method_id.id
    #         } if default_cash_payment_method_id else None,
    #         'other_payment_methods': [{
    #             'name': pm.name,
    #             'amount': sum(orders.payment_ids.filtered(lambda p: p.payment_method_id == pm).mapped('amount')),
    #             'number': len(orders.payment_ids.filtered(lambda p: p.payment_method_id == pm)),
    #             'id': pm.id,
    #             'type': pm.type,
    #         } for pm in other_payment_method_ids],
    #         'is_manager': self.user_has_groups("point_of_sale.group_pos_manager"),
    #         'amount_authorized_diff': self.config_id.amount_authorized_diff if self.config_id.set_maximum_difference else None
    #     }

    def _post_statement_difference(self, amount):
        if self.state != 'opened' and not self.config_id.enable_cash_control:
        # if not self.config_id.enable_cash_control:
            super(PosSession, self)._post_statement_difference(amount)

    def set_opening_control(self, cashbox_value: int, notes: str):
        self.state = 'opened'
        if not self.rescue:
            self.name = self.env['ir.sequence'].with_context(company_id=self.config_id.company_id.id).next_by_code('pos.session')

        cash_payment_method_ids = self.config_id.payment_method_ids.filtered(lambda pm: pm.is_cash_count)
        if cash_payment_method_ids:
            self.opening_notes = notes
            # difference = cashbox_value - self.cash_register_balance_start
            difference = cashbox_value
            self.cash_register_balance_start = cashbox_value
            self._post_cash_details_message('Opening cash', self.cash_register_balance_start, difference, notes)
        elif notes:
            message = _('Opening control message: ')
            message += notes
            self.message_post(body=plaintext2html(message))

    # def _validate_session(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
    #     bank_payment_method_diffs = bank_payment_method_diffs or {}
    #     self.ensure_one()
    #     sudo = self.user_has_groups('point_of_sale.group_pos_user')
    #     if self.order_ids or self.sudo().statement_line_ids:
    #         self.cash_real_transaction = sum(self.sudo().statement_line_ids.mapped('amount'))
    #         if self.state == 'closed':
    #             raise UserError(_('This session is already closed.'))
    #         self._check_if_no_draft_orders()
    #         self._check_invoices_are_posted()
    #         cash_difference_before_statements = self.cash_register_difference
    #         if self.update_stock_at_closing:
    #             self._create_picking_at_end_of_session()
    #             self.order_ids.filtered(lambda o: not o.is_total_cost_computed)._compute_total_cost_at_session_closing(self.picking_ids.move_ids)
    #         try:
    #             with self.env.cr.savepoint():
    #                 data = self.with_company(self.company_id).with_context(check_move_validity=False, skip_invoice_sync=True)._create_account_move(balancing_account, amount_to_balance, bank_payment_method_diffs)
    #         except AccessError as e:
    #             if sudo:
    #                 data = self.sudo().with_company(self.company_id).with_context(check_move_validity=False, skip_invoice_sync=True)._create_account_move(balancing_account, amount_to_balance, bank_payment_method_diffs)
    #             else:
    #                 raise e
    #
    #         try:
    #             balance = sum(self.move_id.line_ids.mapped('balance'))
    #             with self.move_id._check_balanced({'records': self.move_id.sudo()}):
    #                 pass
    #         except UserError:
    #             # Creating the account move is just part of a big database transaction
    #             # when closing a session. There are other database changes that will happen
    #             # before attempting to create the account move, such as, creating the picking
    #             # records.
    #             # We don't, however, want them to be committed when the account move creation
    #             # failed; therefore, we need to roll back this transaction before showing the
    #             # close session wizard.
    #             self.env.cr.rollback()
    #             return self._close_session_action(balance)
    #
    #         # self.sudo()._post_statement_difference(cash_difference_before_statements)
    #         if self.move_id.line_ids:
    #             self.move_id.sudo().with_company(self.company_id)._post()
    #             # Set the uninvoiced orders' state to 'done'
    #             self.env['pos.order'].search([('session_id', '=', self.id), ('state', '=', 'paid')]).write({'state': 'done'})
    #         else:
    #             self.move_id.sudo().unlink()
    #         self.sudo().with_company(self.company_id)._reconcile_account_move_lines(data)
    #     else:
    #         self.sudo()._post_statement_difference(self.cash_register_difference)
    #
    #     self.write({'state': 'closed'})
    #     return True


    @api.depends('payment_method_ids', 'order_ids', 'cash_register_balance_start')
    def _compute_cash_balance(self):
        for session in self:
            cash_payment_method = session.payment_method_ids.filtered('is_cash_count')[:1]
            if cash_payment_method:
                total_cash_payment = 0.0
                result = self.env['pos.payment']._read_group([('session_id', '=', session.id), ('payment_method_id', '=', cash_payment_method.id)], ['session_id'], ['amount:sum'])
                if result:
                    total_cash_payment = result[0][0] or 0.0

                if session.state == 'closed':
                    total_cash = total_cash_payment
                else:
                    total_cash = sum(session.statement_line_ids.mapped('amount')) + total_cash_payment

                # session.cash_register_balance_end = last_session.cash_register_balance_end_real + session.cash_register_total_entry_encoding
                # session.cash_register_difference = session.cash_register_balance_end_real - session.cash_register_balance_end
                session.cash_register_balance_end = total_cash
                session.cash_register_difference = session.cash_register_balance_end_real - session.cash_register_balance_end
            else:
                # session.cash_register_total_entry_encoding = 0.0
                session.cash_register_balance_end = 0.0
                session.cash_register_difference = 0.0
