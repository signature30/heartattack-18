# -*- coding: utf-8 -*-


from odoo import models, fields, api, _

class Inventory(models.Model):
    _inherit = "stock.inventory"

    business_date = fields.Datetime(string="Business Date", default=fields.Datetime.now)
    
    @api.model
    def default_get(self, default_fields):
        res = super().default_get(default_fields)
        if res.get('business_date'):
            res.update({'accounting_date': res['business_date'] or False})
        return res


    @api.onchange('business_date')
    def onchange_business_date(self):
        if self.business_date:
            self.accounting_date = self.business_date


    def action_validate(self):
        result = super().action_validate()
        self.move_ids.write({'date':self.business_date})
        self.move_ids.move_line_ids.write({'date':self.business_date})
        self.move_ids.stock_valuation_layer_ids.write({'business_date':self.business_date})
        self.move_ids.stock_valuation_layer_ids.account_move_id.button_draft()
        self.move_ids.stock_valuation_layer_ids.account_move_id.write({'name':False,'date':self.accounting_date})
        self.move_ids.stock_valuation_layer_ids.account_move_id.action_post()
        self.move_ids.analytic_account_line_ids.write({'date':self.business_date})
        return result
    

class InventoryLine(models.Model):
    _inherit = "stock.inventory.line"

    inventory_date = fields.Datetime('Inventory Date', readonly=True, compute="_compute_inventory_date", help="Business date of invetory adjustment", store=True)

    @api.depends('inventory_id.business_date')
    def _compute_inventory_date(self):
        for rec in self:
            rec.inventory_date = rec.inventory_id.business_date if rec.inventory_id.business_date else fields.Datetime.now