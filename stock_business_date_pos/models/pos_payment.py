from odoo import models, fields, api, _
from .pos_order import _business_date

class PosPayment(models.Model):
    _inherit = "pos.payment"

    business_date = fields.Date()


    @api.model_create_multi
    def create(self, vals_list):
        res = super(PosPayment, self).create(vals_list)
        for payment in res:
            payment.business_date = _business_date(payment, payment.session_id.start_at)
        return res