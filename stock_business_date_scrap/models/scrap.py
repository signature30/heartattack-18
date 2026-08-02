# -*- coding: utf-8 -*-


from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class PurchaseOrder(models.Model):
    _inherit = "stock.scrap"

    business_date = fields.Datetime(string="Business Date", default=fields.Datetime.now)
    

    def action_validate(self):
        self.move_ids.write({'date':self.business_date})
        result = super().action_validate()
        self.move_ids.write({'date':self.business_date})
        self.move_ids.move_line_ids.write({'date':self.business_date})
        self.move_ids.stock_valuation_layer_ids.write({'business_date':self.business_date})
        self.move_ids.stock_valuation_layer_ids.account_move_id.button_draft()
        self.move_ids.stock_valuation_layer_ids.account_move_id.write({'name':False,'date':self.business_date})
        self.move_ids.stock_valuation_layer_ids.account_move_id.action_post()
        self.move_ids.analytic_account_line_ids.write({'date':self.business_date})
        return result