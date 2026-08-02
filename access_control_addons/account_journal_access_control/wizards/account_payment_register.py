from odoo import models, api

class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    @api.model
    def _get_batch_available_journals(self, batch_result):
        payment_type = batch_result["payment_values"]["payment_type"]
        journal_ids = self.env.user.get_mapped_journal_ids(
            "account.payment",
            companies=batch_result["lines"].company_id,
            extra_domain=[("type", "in", ("bank", "cash", "credit"))]
        )[("select", payment_type)]
        journal_ids = list(journal_ids.get("bank", set()) | journal_ids.get("cash", set()) | journal_ids.get("credit", set()))
        return self.env["account.journal"].browse(journal_ids).filtered(payment_type + "_payment_method_line_ids") if journal_ids else self.env["account.journal"]