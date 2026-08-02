from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    internal_transfer_steps = fields.Selection([('one', 'One'), ('two', 'Two')], default='one',
                                               readonly=False,
                                               related='company_id.internal_transfer_steps',
                                               help="Internal Transfer Steps : one means the transfer will be done in one step (inbound and outbound),"
                                                    "two means the transfer will be done in two steps (need to confirm outbound).")
    skip_balance_check = fields.Boolean(string="Skip Balance Check", 
                                        related='company_id.skip_balance_check', 
                                        readonly=False,
                                        help="If enabled, the system will not check for sufficient balance when creating internal transfers.")


class ResCompany(models.Model):
    _inherit = 'res.company'

    internal_transfer_steps = fields.Selection([('one', 'One'), ('two', 'Two')], default='one',
                                               help="Internal Transfer Steps : one means the transfer will be done in one step (inbound and outbound),"
                                                    "two means the transfer will be done in two steps (need to confirm outbound).",)
    skip_balance_check = fields.Boolean(string="Skip Balance Check", default=False,
                                        help="If enabled, the system will not check for sufficient balance when creating internal transfers.")
