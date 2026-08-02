from odoo import models, fields, api

class ResUsers(models.Model):
    _inherit = "res.users"

    payment_full_journal_access = fields.Boolean(string="Full Access")
    account_move_full_journal_access = fields.Boolean(string="Full Access")
    payment_journal_access_line_ids = fields.One2many(comodel_name="account.journal.payment.access.line", inverse_name="user_id", string="Payments Journal Access Lines")
    account_move_journal_access_line_ids = fields.One2many(comodel_name="account.journal.move.access.line", inverse_name="user_id", string="Entries Journal Access Lines")

    @api.model
    def _get_model_journal_access_fnames(self):
        return {
            "account.payment": {"full_access": "payment_full_journal_access", "lines": "payment_journal_access_line_ids"},
            "account.move": {"full_access": "account_move_full_journal_access", "lines": "account_move_journal_access_line_ids"}
        }

    def get_default_journal(self, model, record_type, types, companies=None, extra_domain=None):
        self.ensure_one()
        journals = self.env["account.journal"].search([("type", "in", types), *(companies is not None and self.env["account.journal"]._check_company_domain(companies) or ()), *(extra_domain or ())])
        full_access = self[self._get_model_journal_access_fnames()[model]["full_access"]]
        for line in self[self._get_model_journal_access_fnames()[model]["lines"]]:
            if(line.select and line[record_type]):
                if(line.journal_id):
                    if(line.journal_id in journals):
                        return line.journal_id
                else:
                    full_access = True
        if(full_access):
            return journals[:1]
        return self.env["account.journal"]

    def get_mapped_journal_ids(self, model, companies=None, extra_domain=None):
        self.ensure_one()
        journal_ids = {None: set()}
        for journal in self.env["account.journal"].search_read([*(companies is not None and self.env["account.journal"]._check_company_domain(companies) or ()), *(extra_domain or ())], fields=["id", "type"]):
            if(not journal["type"] in journal_ids):
                journal_ids[journal["type"]] = set()
            journal_ids[None].add(journal["id"])
            journal_ids[journal["type"]].add(journal["id"])

        access_lines = self[self._get_model_journal_access_fnames()[model]["lines"]]
        actions = access_lines._get_action_fnames()
        types = access_lines._get_type_fnames()

        mapped_journal_ids = dict()
        full_access = self[self._get_model_journal_access_fnames()[model]["full_access"]]
        for act in actions:
            for typ in types:
                mapped_journal_ids[(act, typ)] = full_access and journal_ids or {None: set()}
        
        if(not full_access):
            for line in access_lines:
                for act in actions:
                    for typ in line[act] and types or ():
                        key = (act, typ)
                        journal = line.journal_id
                        if(line[typ] and (not journal or journal.id in journal_ids[None]) and mapped_journal_ids[key] is not journal_ids):
                            if(journal):
                                journal_type = journal.type
                                if(not journal_type in mapped_journal_ids[key]):
                                    mapped_journal_ids[key][journal_type] = set()
                                mapped_journal_ids[key][None].add(journal.id)
                                mapped_journal_ids[key][journal_type].add(journal.id)
                            else:
                                mapped_journal_ids[key] = journal_ids
        return mapped_journal_ids