from odoo import models, fields, api, _
from odoo.tools import float_is_zero
from odoo.exceptions import UserError

class posSession(models.Model):
    _inherit = "pos.session"

    def action_pos_session_closing_control(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
        res = super().action_pos_session_closing_control(balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None)
        for rec in self:
            rec.order_ids.business_date = rec.start_at
            rec.picking_ids.write({"scheduled_date": rec.start_at,"date_done": rec.start_at})
            rec.picking_ids.move_ids.write({'date':rec.start_at})
            rec.picking_ids.move_ids.move_line_ids.write({'date':rec.start_at})
            rec.picking_ids.move_ids.stock_valuation_layer_ids.write({'business_date':rec.start_at})
            rec.picking_ids.move_ids.stock_valuation_layer_ids.account_move_id.button_draft()
            rec.picking_ids.move_ids.stock_valuation_layer_ids.account_move_id.write({'name': False, 'date': rec.start_at})
            rec.picking_ids.move_ids.stock_valuation_layer_ids.account_move_id.action_post()
            rec.picking_ids.move_ids.analytic_account_line_ids.write({'date':rec.start_at})
        
        return res

class PosOrder(models.Model):
    _inherit = "pos.order"

    business_date = fields.Date()

    @api.model_create_multi
    def create(self, vals_list):
        res = super(PosOrder, self).create(vals_list)
        res.business_date = res.session_id.start_at
        return res
