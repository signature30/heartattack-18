from odoo import models, fields, api, _

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    consignment_journal_id = fields.Many2one('account.journal',config_parameter='consignment_accounting_entry.consignment_journal_id')