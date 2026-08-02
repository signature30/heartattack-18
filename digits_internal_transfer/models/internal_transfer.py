from odoo import _, api, fields, models
from odoo.exceptions import ValidationError, UserError
from odoo.tools import float_compare


class InternalTransfer(models.Model):
    _name = 'account.internal.transfer'
    _description = 'Internal Transfer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date desc, id desc'

    name = fields.Char(string='Reference', required=True, readonly=True, default='New', copy=False)
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today, tracking=True,
                       states={'posted': [('readonly', True)], 'cancelled': [('readonly', True)]})
    journal_id = fields.Many2one('account.journal', string='From Journal', required=True, tracking=True,
                                 domain="[('type', 'in', ['bank', 'cash']), ('company_id', '=', company_id)]",
                                 states={'posted': [('readonly', True)], 'cancelled': [('readonly', True)]})
    destination_journal_id = fields.Many2one('account.journal', string='To Journal', required=True, tracking=True,
                                             domain="[('type', 'in', ['bank', 'cash']), ('id', '!=', journal_id), ('company_id', '=', company_id)]",
                                             states={'posted': [('readonly', True)], 'cancelled': [('readonly', True)]})
    amount = fields.Monetary(string='Amount', required=True, tracking=True,
                             states={'posted': [('readonly', True)], 'cancelled': [('readonly', True)]})
    currency_id = fields.Many2one('res.currency', string='Currency', required=True,
                                  default=lambda self: self.env.company.currency_id,
                                  states={'posted': [('readonly', True)], 'cancelled': [('readonly', True)]})
    note = fields.Text(string='Notes', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('posted', 'Posted'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', tracking=True, copy=False)
    company_id = fields.Many2one('res.company', string='Company', required=True,
                                 default=lambda self: self.env.company)
    statement_line_ids = fields.One2many('account.bank.statement.line', 'internal_transfer_id',
                                         string='Statement Lines', copy=False)
    outbound_payment = fields.Many2one('account.bank.statement.line', string='Outbound Payment',
                                       copy=False, readonly=True)
    outbound_is_reconciled = fields.Boolean(string='Outbound Payment', related='outbound_payment.is_reconciled', copy=False)
    inbound_payment = fields.Many2one('account.bank.statement.line', string='Inbound Payment',
                                      copy=False, readonly=True)
    inbound_is_reconciled = fields.Boolean(string='Outbound Payment', related='inbound_payment.is_reconciled', copy=False)

    statement_line_count = fields.Integer(compute='_compute_statement_line_count',
                                          string='Statement Line Count')
    internal_transfer_steps = fields.Selection([('one', 'One'), ('two', 'Two')],
                                               string='Steps',
                                               related='company_id.internal_transfer_steps')
    skip_balance_check = fields.Boolean(string='Skip Balance Check',
                                        related='company_id.skip_balance_check',
                                        readonly=True,
                                        help="If enabled, the system will not check for sufficient balance when creating internal transfers.")

    total_transfers = fields.Float(compute='_compute_total_transfers', string='Total Transfers', store=True)
    transfer_count = fields.Integer(compute='_compute_total_transfers', string='Transfer Count', store=True)
    is_reconciled = fields.Boolean(compute='_compute_reconciliation_status', string='Is Reconciled', store=True)
    reconciliation_date = fields.Datetime('Reconciliation Date', readonly=True, copy=False)

    _sql_constraints = [
        ('positive_amount', 'CHECK(amount > 0)', 'Transfer amount must be greater than zero.'),
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                seq_date = fields.Datetime.context_timestamp(
                    self, fields.Datetime.to_datetime(vals['date'])
                ) if 'date' in vals else None
                vals['name'] = self.env['ir.sequence'].with_company(vals.get('company_id')).next_by_code(
                    'account.internal.transfer', sequence_date=seq_date) or _("New")

        return super().create(vals_list)


    def action_post(self):
        self.ensure_one()
        if not self.company_id.transfer_account_id:
            raise UserError(_('Please configure an Internal Transfer Account in company settings.'))

        if self.state != 'draft':
            raise UserError(_('Only draft transfers can be posted.'))

        # Check journal balances if skip_balance_check is not enabled
        if self.journal_id.type in ['bank', 'cash'] and not self.company_id.skip_balance_check:
            if not self.journal_id.default_account_id:
                raise UserError(_('Please configure a default account for journal %s.') % self.journal_id.name)

            domain = [
                ('account_id', '=', self.journal_id.default_account_id.id),
                ('date', '<=', self.date),
                ('move_id.state', '=', 'posted'),
                ('parent_state', '=', 'posted'),
                ('company_id', '=', self.company_id.id)
            ]
            
            result = self.env['account.move.line'].read_group(
                domain=domain,
                fields=['balance:sum'],
                groupby=['account_id']
            )
            balance = result[0]['balance'] if result else 0.0
            print("balance", balance)
            if float_compare(balance, self.amount, precision_rounding=self.currency_id.rounding) < 0:
                raise UserError(_(
                    'Insufficient balance in source journal %(journal)s.\n'
                    'Available balance: %(balance)s %(currency)s'
                ) % {
                    'journal': self.journal_id.name,
                    'balance': self.currency_id.round(balance),
                    'currency': self.currency_id.symbol
                })
        try:
            self.env.cr.execute('SAVEPOINT internal_transfer')
            amount_company = self.currency_id._convert(
                self.amount, self.env.company.currency_id, self.company_id, self.date)
            if not self.outbound_payment:

                # Create outbound payment
                outbound_payment = self.env['account.bank.statement.line'].create({
                    'payment_ref': f"{self.name} - {self.note or ''}",
                    'journal_id': self.journal_id.id,
                    'amount': -self.amount if self.currency_id  == self.journal_id.currency_id else -amount_company,
                    'currency_id': self.currency_id.id,
                    'date': self.date,
                    'internal_transfer_id': self.id,
                })

                if outbound_payment:
                    self.outbound_payment = outbound_payment
                    outbound_payment.move_id.message_post(
                        body_is_html=True,
                        body=_("Created from Internal transfer: %s") % self._get_html_link()
                    )
                    self.message_post(
                        body_is_html=True,
                        body=_("Outbound payment created: %s") % outbound_payment._get_html_link()
                    )
            else:
                self.outbound_payment.amount = -self.amount if self.currency_id  == self.journal_id.currency_id else - amount_company
                self.outbound_payment.journal_id = self.journal_id.id
                self.outbound_payment.move_id.action_post()
            if not self.inbound_payment:
                # Create inbound payment
                inbound_payment = self.env['account.bank.statement.line'].create({
                    'payment_ref': f"{self.name} - {self.note or ''}",
                    'journal_id': self.destination_journal_id.id,
                    'amount': self.amount if self.currency_id  == self.destination_journal_id.currency_id else amount_company,
                    'currency_id': self.currency_id.id,
                    'date': self.date,
                    'internal_transfer_id': self.id,
                })

                if inbound_payment:
                    self.inbound_payment = inbound_payment
                    inbound_payment.move_id.message_post(
                        body_is_html=True,
                        body=_("Created from Internal transfer: %s") % self._get_html_link()
                    )
                    self.message_post(
                        body_is_html=True,
                        body=_("Inbound payment created: %s") % inbound_payment._get_html_link()
                    )
            else:
                self.inbound_payment.amount = self.amount if self.currency_id  == self.destination_journal_id.currency_id else amount_company
                self.inbound_payment.journal_id = self.destination_journal_id.id
                self.inbound_payment.move_id.action_post()

            self.write({'state': 'posted'})

            if self.internal_transfer_steps == 'one':
                self.post_outbound_payment()
                self.post_inbound_payment()
            elif self.internal_transfer_steps == 'two':
                self.post_outbound_payment()

            self.env.cr.execute('RELEASE SAVEPOINT internal_transfer')
        except Exception as e:
            self.env.cr.execute('ROLLBACK TO SAVEPOINT internal_transfer')
            raise UserError(_('Error during transfer posting: %s') % str(e))

    def post_outbound_payment(self):
        self.ensure_one()
        if not self.outbound_payment:
            raise UserError(_('No outbound payment found.'))

        move = self.env['account.move.line'].search([
            ('move_id', '=', self.outbound_payment.move_id.id),
            ('account_id', '=', self.env.company.account_journal_suspense_account_id.id)
        ])
        if move:
            move.account_id = self.env.company.transfer_account_id.id
            self.message_post(body_is_html=True, body=_("Outbound payment posted"))

    def post_inbound_payment(self):
        self.ensure_one()
        if not self.inbound_payment:
            raise UserError(_('No inbound payment found.'))

        move = self.env['account.move.line'].search([
            ('move_id', '=', self.inbound_payment.move_id.id),
            ('account_id', '=', self.env.company.account_journal_suspense_account_id.id)
        ])
        print("IIII", move)
        if move:
            move.account_id = self.env.company.transfer_account_id.id
            self.message_post(body_is_html=True, body=_("Inbound payment posted"))


    def action_cancel(self):
        if any(transfer.state not in ['draft'] for transfer in self):
            raise UserError(_('Only draft transfers can be cancelled.'))
        if self.inbound_payment:
            self.inbound_payment.move_id.button_cancel()
        if self.outbound_payment:
            self.outbound_payment.move_id.button_cancel()
        return self.write({'state': 'cancelled'})

    @api.constrains('journal_id', 'destination_journal_id', 'company_id')
    def _check_journals(self):
        for transfer in self:
            if transfer.journal_id == transfer.destination_journal_id:
                raise ValidationError(_("Source and destination journals must be different."))
            if transfer.journal_id.company_id != transfer.company_id or \
                    transfer.destination_journal_id.company_id != transfer.company_id:
                raise ValidationError(_("The journals must belong to the same company as the transfer."))

    @api.depends('statement_line_ids')
    def _compute_statement_line_count(self):
        for record in self:
            record.statement_line_count = len(record.statement_line_ids)

    def action_view_statement_lines(self):
        self.ensure_one()
        return {
            'name': _('Statement Lines'),
            'res_model': 'account.bank.statement.line',
            'view_mode': 'list,kanban',
            'type': 'ir.actions.act_window',
            'domain': [('internal_transfer_id', '=', self.id)],
            'context': {'create': False},
        }

    @api.depends('company_id')
    def _compute_total_transfers(self):
        for record in self:
            domain = [
                ('company_id', '=', record.company_id.id),
                ('state', '=', 'posted'),
                ('date', '>=', fields.Date.context_today(self).replace(day=1)),  # First day of current month
            ]
            transfers = self.search(domain)
            record.total_transfers = sum(transfers.mapped('amount'))
            record.transfer_count = len(transfers)

    @api.depends('outbound_payment.is_reconciled', 'inbound_payment.is_reconciled')
    def _compute_reconciliation_status(self):
        for record in self:
            is_reconciled = False
            if record.outbound_payment and record.inbound_payment:
                is_reconciled = record.outbound_payment.is_reconciled and record.inbound_payment.is_reconciled
                if is_reconciled and not record.reconciliation_date:
                    record.reconciliation_date = fields.Datetime.now()
            record.is_reconciled = is_reconciled

    @api.model
    def _name_search(self, name='', args=None, operator='ilike', limit=100):
        args = args or []
        domain = []
        if name:
            domain = ['|',
                      ('name', operator, name),
                      ('note', operator, name)]
        return self._search(domain + args, limit=limit)

    def copy(self, default=None):
        self.ensure_one()
        default = dict(default or {})
        # if 'name' not in default:
        #     default['name'] = _("%s (copy)") % self.name
        default['date'] = fields.Date.context_today(self)
        return super().copy(default)

    def action_draft(self):
        for rec in self:
            if rec.state == 'cancelled':
                self.write({'state': 'draft'})
            elif rec.state == 'posted':
                rec.outbound_payment.move_id.button_draft()
                rec.inbound_payment.move_id.button_draft()
                self.write({'state': 'draft'})
            if rec.outbound_payment:
                rec.outbound_payment.amount = 0
                # for move in rec.outbound_payment:
                #     move.move_id.button_draft()
                # rec.outbound_payment.move_id.button_draft()
            if rec.inbound_payment:
                for move in rec.outbound_payment:
                    move.move_id.button_draft()
                rec.inbound_payment.move_id.button_draft()
#
