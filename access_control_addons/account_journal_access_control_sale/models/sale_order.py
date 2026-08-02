from odoo import models, fields, api

class SaleOrder(models.Model):
    _inherit = "sale.order"

    has_journal_access = fields.Boolean(readonly=True, store=False, compute="_compute_has_journal_access")

    def _compute_has_journal_access(self):
        get_journal_ids = self.env.user.get_mapped_journal_ids
        company = self.env.company
        has_journal_access = {}
        for record in self:
            _company = record.company_id or company
            company_id = _company.id
            if(company_id not in has_journal_access):
                journal_ids = get_journal_ids("account.move", companies=_company, extra_domain=[("type", '=', "sale")])
                has_journal_access[company_id] = bool(journal_ids[("select", "out_invoice")].get("sale") or journal_ids[("select", "out_refund")].get("sale")) or False
            record.has_journal_access = has_journal_access[company_id]

    @api.model
    def _apply_journal_access_control_view_mods(self, arch):
        for tag in arch.xpath("//button[@id='create_invoice']") + arch.xpath("//button[@id='create_invoice_percentage']"):
            if(tag.attrib.get("invisible", "").strip()):
                tag.attrib["invisible"] += " or not has_journal_access"
            else:
                tag.attrib["invisible"] = "not has_journal_access"

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        arch, view = super(SaleOrder, self)._get_view(view_id=view_id, view_type=view_type, options=options)
        if(view_type == "form"):
            self._apply_journal_access_control_view_mods(arch)
        return arch, view