from odoo import models, fields


class AccountAccount(models.Model):
    _inherit = 'account.account'

    compacted = fields.Boolean(
        'Compacte entries.', help='If flagged, no details will be displayed in the Standard report, only compacted amounts.', default=False)
    
    type_third_parties = fields.Selection([('no', 'No'), ('supplier', 'Supplier'),
                                          ('customer', 'Customer')], string='Third Partie', required=True, default='no')

    code = fields.Char(
        store=True,   
    )

    custom_code = fields.Char(
        store=True,
        compute='_compute_custom_code',
    )

    def _compute_custom_code(self):
        for account in self:
            if account.code:
                account.custom_code = account.code
            else:
                account.custom_code = account.name


class AccountFullReconcile(models.Model):
    _inherit = 'account.full.reconcile'

    name = fields.Char(
        store=True,
    )