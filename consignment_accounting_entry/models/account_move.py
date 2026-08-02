from odoo import models, fields, api, _
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = 'account.move'

    source_invoice_id = fields.Many2one('account.move', string="Source Invoice", readonly=True, index=True)
    consignment_entry_ids = fields.One2many('account.move', 'source_invoice_id', string="Consignment Entries", readonly=True, domain="_get_consignment_domain")

    def _get_consignment_domain(self):
        journal_id = self.env['ir.config_parameter'].sudo().get_param('consignment_accounting_entry.consignment_journal_id', default=False)
        domain = [('move_type', '=', 'entry'),]
        if journal_id:
            try:
                domain.append(('journal_id', '=', int(journal_id)))
            except ValueError:
                pass
        return domain

    def action_post(self):
        res = super().action_post()
        invoices = self.filtered(lambda m: m.state == 'posted' and m.move_type == 'out_invoice')
        if not invoices:
            return res
        consignment_vals_list = []
        for move in invoices:
            consignment_vals_list.extend(move._prepare_consignment_move_vals())
        if consignment_vals_list:
            consignment_moves = self.env['account.move'].sudo().create(consignment_vals_list)
            consignment_moves.action_post()
        return res


    def button_draft(self):
        res = super().button_draft()
        consignment_moves = self.env['account.move'].search([('source_invoice_id', 'in', self.ids), ('move_type', '=', 'entry')])
        if consignment_moves:
            consignment_moves.button_draft()
            consignment_moves.button_cancel()
        return res

    def _prepare_consignment_move_vals(self):
        self.ensure_one()
        vals_list = []
        journal = self.env['ir.config_parameter'].sudo().get_param('consignment_accounting_entry.consignment_journal_id', default='0')
        if not journal:
            raise UserError(_("Consignment Journal is not not.\nGo to Accounting > Settings > Consigment Settings and set a journal."))
        ref = self.name or _('Invoice')
        
        for line in self.invoice_line_ids:
            product = line.product_id
            if not product:
                continue
            categ = product.categ_id
            consignor = categ.partner_id
            account = line.account_id
            if not consignor or not account.is_consignment:
                continue

            amount = abs(line.price_subtotal) or abs(line.balance)
            debit_line = {
                'name': ref,
                'product_id': product.id,
                'account_id': account.id,
                'debit': amount,
                'credit': 0.0,
                'partner_id': False,
            }
            payable_account = consignor.property_account_payable_id
            if not payable_account:
                raise UserError(_("Consignor has no account payable set."))

            credit_line = {
                'name': ref,
                'product_id': product.id,
                'account_id': payable_account.id,
                'debit': 0.0,
                'credit': amount,
                'partner_id': consignor.id,
            }

            vals_list.append({
                'journal_id': int(journal),
                'ref': f"{ref}",
                'date': self.invoice_date,
                'move_type': 'entry',
                'currency_id': self.currency_id.id,
                'source_invoice_id': self.id,
                'line_ids': [(0, 0, debit_line), (0, 0, credit_line)],
            })
        return vals_list

    def action_view_consignment_moves(self):
        self.ensure_one()
        domain = [('source_invoice_id', '=', self.id),('move_type', '=', 'entry')]
        consignment_journal_id = self.env['ir.config_parameter'].sudo().get_param('consignment_accounting_entry.consignment_journal_id', default=False)
        if consignment_journal_id:
            try:
                domain.append(('journal_id', '=', int(consignment_journal_id)))
            except ValueError:
                pass
        action = self.env.ref('account.action_move_line_form').read()[0]
        action.update({
            'name': _('Consignment Entries'),
            'domain': domain,
            'views': [
                (self.env.ref('account.view_move_tree').id, 'list'),
                (self.env.ref('account.view_move_form').id, 'form'),
            ],
            'context': {
                'default_move_type': 'entry',
                'search_default_posted': 1,
                'create': False,  
            },
            'help': _("These are the automatic consignment liability entries generated from this invoice."),
        })
        if not self.env['account.move'].search_count(domain):
            action['views'] = [(False, 'kanban')]
            action['help'] = _("No consignment entries have been generated yet for this invoice.")

        return action