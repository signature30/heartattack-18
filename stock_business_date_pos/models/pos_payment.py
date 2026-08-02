from odoo import models, fields, api, _

class PosPayment(models.Model):
    _inherit = "pos.payment"

    business_date = fields.Date()


    @api.model_create_multi
    def create(self, vals_list):
        res = super(PosPayment, self).create(vals_list)
        res.business_date = res.session_id.start_at
        return res