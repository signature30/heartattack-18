from odoo import models, fields, api, _
from odoo.exceptions import AccessError

class AccountPayment(models.Model):
    _inherit = "account.payment"

    can_post_journal = fields.Boolean(string="Can Post Journal", readonly=True, store=False, compute="_compute_can_post_journal")

    def _compute_available_journal_ids(self):
        company_id = self.env.company.id
        mapped_journal_ids = self.env.user.get_mapped_journal_ids(
            "account.payment",
            extra_domain=['|', ("company_id", "parent_of", company_id), ("company_id", "child_of", company_id), ("type", "in", ("bank", "cash", "credit"))]
        )
        journal_browse = self.env["account.journal"].browse
        for record in self:
            journal_ids = mapped_journal_ids[("select", record.payment_type)]
            journal_ids = list(journal_ids.get("bank", set()) | journal_ids.get("cash", set()) | journal_ids.get("credit", set()))
            record.available_journal_ids = journal_ids and journal_browse(journal_ids).filtered(record.payment_type + "_payment_method_line_ids") or False

    def _compute_journal_id(self):
        get_journal = self.env.user.get_default_journal
        company = self.env.company
        journals = {}
        for record in self:
            _company = record.company_id or company
            key = (record.payment_type, _company.id)
            if(not key in journals):
                journals[key] = get_journal("account.payment", key[0], ("bank", "cash", "credit"), companies=_company)
            record.journal_id = journals[key]

    @api.depends("payment_type", "journal_id")
    def _compute_can_post_journal(self):
        mapped_journal_ids = self.env.user.get_mapped_journal_ids("account.payment")
        for record in self:
            record.can_post_journal = record.journal_id.id in mapped_journal_ids[("post", record.payment_type)][None]

    def _check_can_post_journal(self, raise_exception=True):
        if(not self):
            return
        if(all(record.can_post_journal for record in self)):
            return True
        elif(raise_exception):
            raise AccessError(_("You are not authorized for this action!"))
        return False

    def action_validate(self):
        self._check_can_post_journal()
        return super(AccountPayment, self).action_validate()

    def action_post(self):
        self._check_can_post_journal()
        return super(AccountPayment, self).action_post()

    @api.model
    def _apply_journal_access_control_view_mods(self, arch):
        for tag in arch.xpath("//button[@name='action_post']") + arch.xpath("//button[@name='action_validate']"):
            if(tag.attrib.get("invisible", "").strip()):
                tag.attrib["invisible"] += " or not can_post_journal"
            else:
                tag.attrib["invisible"] = "not can_post_journal"

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        arch, view = super(AccountPayment, self)._get_view(view_id=view_id, view_type=view_type, options=options)
        if(view_type == "form"):
            self._apply_journal_access_control_view_mods(arch)
        return arch, view