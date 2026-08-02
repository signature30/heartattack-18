from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PosSession(models.Model):
    _inherit = 'pos.session'

    def try_cash_in_out(self, _type, amount, reason, extras, employee):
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
            if employee:
                line.move_id.write({'employee_id':employee, 'pos_session_ids': [(4,self.id)]})