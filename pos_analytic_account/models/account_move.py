# -*- coding: utf-8 -*-

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


from odoo import models

class PosSession(models.Model):
    _inherit = 'pos.session'

    def action_pos_session_close(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
        res = super().action_pos_session_close(balancing_account, amount_to_balance, bank_payment_method_diffs)

        analytic_account = self.config_id.analytic_distribution_id
        if analytic_account:
            all_lines = (
                self.move_id.line_ids
                | self.statement_line_ids.mapped('move_id.line_ids')
                | self.bank_payment_ids.mapped('move_id.line_ids')
                | self.picking_ids.move_ids.account_move_ids.line_ids
                | self.order_ids.account_move.line_ids
                | self.order_ids.payment_ids.account_move_id.line_ids
            )
            analytic_lines = all_lines.filtered(lambda l: l.account_id.pos_analytic_account)
            for line in analytic_lines:
                line.analytic_distribution = {analytic_account.id: 100}
        return res


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    analytic_distribution = fields.Json(
        string='Analytic Distribution',
        compute="_compute_analytic_distribution", store=True, copy=True, readonly=False,
    )

    @api.depends('account_id')
    def _compute_analytic_distribution(self):
        for line in self:
            move = line.move_id
            line.analytic_distribution = {}
            analytic_distribution = {}
            stock_move = ( move.stock_move_id or self.env['stock.move'].search([('account_move_ids', 'in', move.id)], limit=1) or 
            (move.stock_valuation_layer_ids[:1].stock_move_id if move.stock_valuation_layer_ids else False)
        )
            location_dest_id = stock_move.location_dest_id if stock_move else False
            location_id = stock_move.location_id if stock_move else False

            if location_dest_id and location_dest_id.scrap_location:
                inventory_analytic_account = self.env['inventory.analytic.account'].search([
                    ('location_id', '=', location_dest_id.id),
                    ('account_id', '=', line.account_id.id),
                ], limit=1)
                if inventory_analytic_account:
                    analytic_distribution[inventory_analytic_account.scrap_analytic_account_id.id] = 100
            elif line.account_id.pos_analytic_account:
                if move.pos_order_ids:
                    pass # POS entries are handled in pos.session
                else:
                    analytic_account = (
                        location_dest_id.adjustement_analytic_account_id
                        or location_id.adjustement_analytic_account_id
                    ) if location_dest_id or location_id else False
                    if analytic_account:
                        analytic_distribution[analytic_account.id] = 100
            
            line.analytic_distribution = analytic_distribution