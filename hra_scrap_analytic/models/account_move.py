from odoo import models, fields, api

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    analytic_distribution = fields.Json(
        inverse="_inverse_analytic_distribution",
        compute="_compute_analytic_distribution",
        readonly=False
    )

    stock_move_id = fields.Many2one(
        'stock.move',
        related='move_id.stock_move_id', 
        store=True
    )

    @api.depends('stock_move_id.analytic_distribution')
    def _compute_analytic_distribution(self):
        for line in self:
            if line.move_id.analytic_distribution and line.credit == 0.0:
                line.analytic_distribution = line.move_id.analytic_distribution
            else:
                pass