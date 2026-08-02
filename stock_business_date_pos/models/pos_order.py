from odoo import models, fields, api, _
from odoo.tools import float_is_zero
from odoo.exceptions import UserError


def _business_date(record, start_at):
    """Convert a session's start_at (Datetime, stored in UTC) to the calendar
    date it falls on in the acting user's timezone - the same conversion the
    "Opening Date" field goes through for display. Assigning start_at directly
    to a Date field instead truncates the raw UTC value, which is off by a day
    whenever the local time crosses midnight relative to UTC.
    """
    return fields.Date.context_today(record, timestamp=start_at) if start_at else False


class posSession(models.Model):
    _inherit = "pos.session"

    def _create_account_move(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
        data = super()._create_account_move(balancing_account, amount_to_balance, bank_payment_method_diffs)
        if self.start_at:
            business_date = _business_date(self, self.start_at)
            self.move_id.date = business_date
            # Cash statement lines are posted immediately on creation (unlike move_id,
            # which is still draft here), but reconciliation against them only happens
            # later in _reconcile_account_move_lines, so it's still safe to reset them
            # to draft, redate, and repost at this point.
            lines = self.statement_line_ids
            posted_moves = lines.filtered(lambda l: l.state == 'posted').move_id
            draft_lines = lines - lines.filtered(lambda l: l.state == 'posted')
            if posted_moves:
                posted_moves.button_draft()
                posted_moves.write({'date': business_date})
                posted_moves.action_post()
            if draft_lines:
                draft_lines.write({'date': business_date})
        return data

    def action_pos_session_closing_control(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
        res = super().action_pos_session_closing_control(balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None)
        for rec in self:
            business_date = _business_date(rec, rec.start_at)
            rec.order_ids.business_date = business_date
            rec.picking_ids.write({"scheduled_date": rec.start_at,"date_done": rec.start_at})
            rec.picking_ids.move_ids.write({'date':rec.start_at})
            rec.picking_ids.move_ids.move_line_ids.write({'date':rec.start_at})
            rec.picking_ids.move_ids.stock_valuation_layer_ids.write({'business_date':rec.start_at})
            rec.picking_ids.move_ids.stock_valuation_layer_ids.account_move_id.button_draft()
            rec.picking_ids.move_ids.stock_valuation_layer_ids.account_move_id.write({'name': False, 'date': business_date})
            rec.picking_ids.move_ids.stock_valuation_layer_ids.account_move_id.action_post()
            rec.picking_ids.move_ids.analytic_account_line_ids.write({'date':business_date})

        return res

class PosOrder(models.Model):
    _inherit = "pos.order"

    business_date = fields.Date()

    @api.model_create_multi
    def create(self, vals_list):
        res = super(PosOrder, self).create(vals_list)
        for order in res:
            order.business_date = _business_date(order, order.session_id.start_at)
        return res
