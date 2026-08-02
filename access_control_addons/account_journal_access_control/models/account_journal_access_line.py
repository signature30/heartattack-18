from odoo import models, fields, api

class AccountJournalAccessLine(models.AbstractModel):
    _name = "account.journal.access.line"
    _order = "sequence, id"

    @api.model
    def _get_journal_id_domain(self):
        return "[]"

    sequence = fields.Integer(string="Sequence")
    user_id = fields.Many2one(comodel_name="res.users", string="User", required=True, readonly=True, index=True, ondelete="cascade")
    journal_id = fields.Many2one(comodel_name="account.journal", string="Journal", copy=False, ondelete="cascade", domain=lambda self: self._get_journal_id_domain())
    select = fields.Boolean(string="Select", default=True)
    post = fields.Boolean(string="Post")

    @api.model
    def _get_action_fnames(self):
        return {"select", "post"}

class AccountJournalPaymentAccessLine(models.Model):
    _name = "account.journal.payment.access.line"
    _inherit = "account.journal.access.line"

    outbound = fields.Boolean(string="Send")
    inbound = fields.Boolean(string="Receive")

    @api.model
    def _get_journal_id_domain(self):
        return "[('type', 'in', ('bank', 'cash', 'credit'))]"

    @api.model
    def _get_type_fnames(self):
        return {"outbound", "inbound"}

class AccountJournalMoveAccessLine(models.Model):
    _name = "account.journal.move.access.line"
    _inherit = "account.journal.access.line"

    entry = fields.Boolean(string="Journal Entry")
    out_invoice = fields.Boolean(string="Customer Invoice")
    out_refund = fields.Boolean(string="Customer Credit Note")
    out_receipt = fields.Boolean(string="Sales Receipt")
    in_invoice = fields.Boolean(string="Vendor Bill")
    in_refund = fields.Boolean(string="Vendor Credit Note")
    in_receipt = fields.Boolean(string="Purchase Receipt")

    @api.model
    def _get_journal_id_domain(self):
        return "[('type', 'in', ('sale', 'purchase', 'general'))]"

    @api.model
    def _get_type_fnames(self):
        return {"entry", "out_invoice", "out_refund", "out_receipt", "in_invoice", "in_refund", "in_receipt"}