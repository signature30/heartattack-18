from odoo import models, fields, api, _
from odoo.exceptions import UserError, AccessError

class AccountMove(models.Model):
    _inherit = "account.move"

    can_post_journal = fields.Boolean(string="Can Post Journal", readonly=True, store=False, compute="_compute_can_post_journal")

    @api.depends("move_type", "journal_id")
    def _compute_can_post_journal(self):
        mapped_journal_ids = self.env.user.get_mapped_journal_ids("account.move")
        for record in self:
            record.can_post_journal = record.journal_id.id in mapped_journal_ids[("post", record.move_type)][None]

    def _compute_suitable_journal_ids(self):
        get_journal_ids = self.env.user.get_mapped_journal_ids
        company = self.env.company
        journal_ids = {}
        for record in self:
            _company = record.company_id or company
            company_id = _company.id
            if(company_id not in journal_ids):
                journal_ids[company_id] = get_journal_ids("account.move", companies=_company)
            record.suitable_journal_ids = list(journal_ids[company_id][("select", record.move_type)].get(record.invoice_filter_type_domain or "general", ())) or False

    def _search_default_journal(self):
        if self.statement_line_ids.statement_id.journal_id:
            return self.statement_line_ids.statement_id.journal_id[:1]

        journal_types = self._get_valid_journal_types()
        company = self.company_id or self.env.company
        journal = self.env.user.get_default_journal("account.move", self.move_type, journal_types, companies=company)
        if not journal:
            error_msg = self.env["account.journal"]._build_no_journal_error_msg(company.display_name, journal_types)
            raise UserError(error_msg)
        return journal

    def _check_can_post_journal(self, raise_exception=True):
        if(not self):
            return
        if(all(record.can_post_journal for record in self)):
            return True
        elif(raise_exception):
            raise AccessError(_("You are not authorized for this action!"))
        return False

    def action_post(self):
        self._check_can_post_journal()
        return super(AccountMove, self).action_post()

    @api.model
    def _apply_journal_access_control_view_mods(self, arch):
        for tag in arch.xpath("//button[@name='action_post']"):
            if(tag.attrib.get("invisible", "").strip()):
                tag.attrib["invisible"] += " or not can_post_journal"
            else:
                tag.attrib["invisible"] = "not can_post_journal"

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        arch, view = super(AccountMove, self)._get_view(view_id=view_id, view_type=view_type, options=options)
        if(view_type == "form"):
            self._apply_journal_access_control_view_mods(arch)
        return arch, view