# -*- coding: utf-8 -*-


from odoo import models,_
from odoo.exceptions import UserError

class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _set_scheduled_date(self):
        for picking in self:
            if not picking.pos_session_id and picking.state in ('done', 'cancel'):
                raise UserError(_("You cannot change the Scheduled Date on a done or cancelled transfer."))
            if picking.scheduled_date:
                picking.move_ids.write({'date': picking.scheduled_date})

class StockMove(models.Model):
    _inherit = "stock.move"

    def _prepare_account_move_vals(self, credit_account_id, debit_account_id, journal_id, qty, description, svl_id, cost):
        res = super()._prepare_account_move_vals(credit_account_id, debit_account_id, journal_id, qty, description, svl_id, cost)
        res['date'] = self.picking_id.pos_session_id.start_at if self.picking_id.pos_session_id else self.date
        return res