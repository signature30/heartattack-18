# -*- coding: utf-8 -*-


from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import ast
import logging

_logger = logging.getLogger(__name__)

class StockPicking(models.Model):
    _inherit = "stock.picking"

    def button_validate(self):
        res = super().button_validate()
        for pick in self:
            if pick.scheduled_date:
                pick.move_ids.write({'date': pick.scheduled_date})
                pick.move_ids.move_line_ids.write({'date': pick.scheduled_date})
                pick.move_ids.stock_valuation_layer_ids.write({'business_date': pick.scheduled_date})
                pick.move_ids.stock_valuation_layer_ids.account_move_id.button_draft()
                pick.move_ids.stock_valuation_layer_ids.account_move_id.write({'name': False, 'date': pick.scheduled_date})
                pick.move_ids.stock_valuation_layer_ids.account_move_id.action_post()
                pick.move_ids.analytic_account_line_ids.write({'date': pick.scheduled_date})
        return res

    def _action_done(self):
        if self.sale_id and "is_delivery_set_to_done" in self.sale_id.warehouse_id._fields \
                and self.sale_id.warehouse_id.is_delivery_set_to_done:
            self.scheduled_date = self.sale_id.business_date
        res = super()._action_done()
        if self.sale_id and "is_delivery_set_to_done" in self.sale_id.warehouse_id._fields \
                and self.sale_id.warehouse_id.is_delivery_set_to_done:
            self.write({'date_done': self.sale_id.business_date, 'priority': '0'})
        else:
            self.write({'date_done': self.scheduled_date, 'priority': '0'})
        return res

class StockValuationLayer(models.Model):
    """Stock Valuation Layer"""

    _inherit = 'stock.valuation.layer'

    business_date = fields.Datetime(string="Business Date")


class StockQuantityHistory(models.TransientModel):
    _inherit = "stock.quantity.history"

    def open_at_date(self):
        action = super().open_at_date()

        if not self.inventory_datetime:
            return action

        # stock_account's open_at_date puts a domain like:
        #   [('create_date', '<=', datetime), ...]
        # on the stock.valuation.layer list. We replace it to use
        # business_date when set, falling back to create_date for old/unset rows.
        to_dt = self.inventory_datetime

        # Preserve any product filter clauses that super() may have appended
        # (e.g. product_id / product_template_id context filters).
        existing_domain = action.get('domain', [])
        product_clauses = [
            clause for clause in existing_domain
            if isinstance(clause, (list, tuple))
            and clause[0] in ('product_id', 'product_id.product_tmpl_id')
        ]

        business_date_domain = [
            '|',
            # SVL rows that HAVE a business_date: use it
            '&', ('business_date', '!=', False), ('business_date', '<=', to_dt),
            # SVL rows with NO business_date: fall back to create_date
            '&', ('business_date', '=', False), ('create_date', '<=', to_dt),
        ]

        action['domain'] = business_date_domain + product_clauses

        # Also keep to_date in context for _compute_value_svl (product list path)
        raw_ctx = action.get('context', {})
        if isinstance(raw_ctx, str):
            try:
                ctx = ast.literal_eval(raw_ctx)
            except Exception:
                ctx = {}
        else:
            ctx = dict(raw_ctx or {})
        ctx['to_date'] = to_dt
        action['context'] = ctx

        _logger.debug(
            "StockQuantityHistory.open_at_date: filtering SVL by business_date up to %s",
            to_dt,
        )
        return action

