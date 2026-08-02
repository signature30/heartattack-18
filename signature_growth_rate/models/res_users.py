from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ResUsers(models.Model):
    _inherit = 'res.users'

    def write(self, vals):
        res = super(ResUsers, self).write(vals)
        if 'default_operation_growth_rate_ids' in vals:
            rule_operation_growth_rate_ids = self.env.ref('signature_growth_rate.rule_filter_growth_by_operation_type')
            if rule_operation_growth_rate_ids:
                rule_operation_growth_rate_ids.active = False
                rule_operation_growth_rate_ids.active = True
        return res
