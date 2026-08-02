from markupsafe import Markup

from odoo import _, api, fields, models


class AccountPayment(models.Model):
    _inherit = 'account.payment'
    internal_transfer = fields.Boolean(default=False)

    @api.onchange('journal_id')
    def _onchange_journal_id_internal(self):
        if self._context.get('internal_transfer'):
            self.internal_transfer = True
            self.is_internal_transfer = True
            self.payment_type = 'outbound'


class AccountBankStatementLine(models.Model):
    _inherit = 'account.bank.statement.line'

    transaction_type = fields.Selection([
        ('send', 'Send'),
        ('receive', 'Receive'),
    ], string='Transaction Type', default='send')
    to_amount = fields.Monetary(string='To Amount', currency_field='currency_id')
    note = fields.Text(string='Transaction Notes')
    is_internal_transfer = fields.Boolean(string='Is Internal Transfer', default=False)
    destination_journal_id = fields.Many2one('account.journal', string='To Journal',
                                             domain="[('type', 'in', ['bank', 'cash']), ('id', '!=', journal_id)]")
    internal_transfer_id = fields.Many2one('account.internal.transfer', string='Internal Transfer', readonly=True)

    @api.onchange('transaction_type', 'to_amount')
    def _onchange_transaction_type(self):
        self.amount = -self.to_amount
        if self.transaction_type == 'receive':
            self.amount = self.to_amount
        elif self.transaction_type == 'send':
            self.amount = -self.to_amount

    def action_save_close(self):
        return {'type': 'ir.actions.act_window_close'}

    def action_save_new(self):
        action = self.env['ir.actions.act_window']._for_xml_id(
            'digits_internal_transfer.action_bank_statement_line_form_bank_rec_widget')
        action['context'] = {'default_journal_id': self._context['default_journal_id']}
        return action

    @api.model
    def _action_open_bank_reconciliation_widget(self, extra_domain=None, default_context=None, name=None,
                                                kanban_first=True):
        context = default_context or {}
        # views = [
        #     (self.env.ref('digits_internal_transfer.view_bank_statement_line_kanban_bank_rec_widget').id, 'kanban'),
        #     (self.env.ref('digits_internal_transfer.view_bank_statement_line_tree_bank_rec_widget').id, 'list'),
        # ]
        helper = Markup("<p class='o_view_nocontent_smiling_face'>{}</p><p>{}</p>").format(
            _("Nothing to do here!"),
            _("No transactions matching your filters were found."),
        )
        return {
            'name': name or _("Bank Reconciliation"),
            'type': 'ir.actions.act_window',
            'res_model': 'account.bank.statement.line',
            'context': context,
            'view_mode': 'kanban,list' if kanban_first else 'list,kanban',
            # 'views': views if kanban_first else views[::-1],
            'domain': [('state', '!=', 'cancel')] + (extra_domain or []),
            'help': helper,
        }


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    def action_new_transaction(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id(
            'digits_internal_transfer.action_bank_statement_line_form_bank_rec_widget')
        action['context'] = {'default_journal_id': self.id}
        return action

    def open_action(self):
        if self.type in ('bank', 'cash') and not self._context.get('action_name'):
            self.ensure_one()
            return self.env['account.bank.statement.line']._action_open_bank_reconciliation_widget(
                extra_domain=[('line_ids.account_id', '=', self.default_account_id.id)],
                default_context={
                    'default_journal_id': self.id,
                    'search_default_journal_id': self.id,
                },
            )
        return super().open_action()
