# -*- coding: utf-8 -*-


from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    business_date = fields.Datetime(string="Business Date", default=fields.Datetime.now)
    

    def button_approve(self, force=False):
        result = super().button_approve(force=force)
        self.picking_ids.write({'scheduled_date': self.business_date})
        return result
    

    def _prepare_invoice(self):
        """Inject business_date as both the bill date and accounting date."""
        vals = super()._prepare_invoice()
        if self.business_date:
            vals['invoice_date'] = self.business_date.date()
            vals['date'] = self.business_date.date()
        return vals