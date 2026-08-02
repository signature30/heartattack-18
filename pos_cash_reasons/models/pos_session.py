from odoo import models, fields, api
from odoo.exceptions import UserError
import logging
_logger = logging.getLogger(__name__)
class PosSession(models.Model):
    _inherit = 'pos.session'

    @api.model
    def _load_pos_data_models(self, config_id):
       """load the data to the pos.config.models"""
       data = super()._load_pos_data_models(config_id)
       data += ['pos.cash.model']
       return data

    def _prepare_account_bank_statement_line_vals(self, session, sign, amount, reason, extras):
        vals = super()._prepare_account_bank_statement_line_vals(session, sign, amount, reason, extras)
        reason_ref = reason.replace('\n', ' - ')
        vals['payment_ref'] = f"{session.name} - {extras['translatedType']} - {reason_ref}"
        return vals

    def try_cash_in_out(self, _type, amount, reason, extras):
        sign = 1 if _type == 'in' else -1
        sessions = self.filtered('cash_journal_id')
        if not sessions:
            raise UserError(_("There is no cash payment method for this PoS Session"))

        vals_list = [
            self._prepare_account_bank_statement_line_vals(session, sign, amount, reason, extras)
            for session in sessions
        ]

        line = self.env['account.bank.statement.line'].create(vals_list)
        if line.move_id:
            line.move_id.ref = line.payment_ref

        return line