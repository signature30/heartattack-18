from odoo import models, api, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)
class AccountBankStatementLine(models.Model):
    _inherit = 'account.bank.statement.line'

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)
        for i, rec in enumerate(res):
            pos_session = rec.pos_session_id
            if not pos_session or not rec.move_id:
                continue
            parts = (rec.payment_ref or '').split(' - ')
            reason_name = parts[-1].strip() if parts else ''

            cash_model = self.env['pos.cash.model'].search([
                ('name', '=', reason_name),
                ('pos_config_ids', 'in', pos_session.config_id.id),
            ], limit=1)
            if not cash_model or not cash_model.account_id:
                continue
            move = rec.move_id
            move.button_draft()
            suspense_lines = move.line_ids.filtered(
                lambda l: l.account_id == l.journal_id.suspense_account_id
            )
            if suspense_lines:
                suspense_lines.write({'account_id': cash_model.account_id.id})
            move.ref = rec.payment_ref
        return res