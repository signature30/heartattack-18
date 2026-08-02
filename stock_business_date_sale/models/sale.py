# -*- coding: utf-8 -*-


from odoo import models, fields, api, _

class PurchaseOrder(models.Model):
    _inherit = "sale.order"

    business_date = fields.Datetime(string="Business Date", default=fields.Datetime.now)
    

    def action_confirm(self):
        result = super().action_confirm()
        self.date_order = self.business_date
        self.picking_ids.filtered(
            lambda p: p.state not in ('done', 'cancel')
        ).write({'scheduled_date': self.business_date})
        return result
    
    def _prepare_invoice(self):
        """Inject business_date as both the invoice date and accounting date."""
        vals = super()._prepare_invoice()
        if self.business_date:
            vals['invoice_date'] = self.business_date.date()
            vals['invoice_date_due'] = self.business_date.date()
            vals['date'] = self.business_date.date()
        return vals