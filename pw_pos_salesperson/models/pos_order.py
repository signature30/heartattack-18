# -*- coding: utf-8 -*-
from odoo import api, fields, models, _


class PosOrder(models.Model):
    _inherit = 'pos.order'

    salesperson_id = fields.Many2one(comodel_name="hr.employee", compute="_compute_saleperson",string='Salesperson', index=True)

    def _compute_saleperson(self):
        for rec in self:
            if rec.lines:
                salesperson_ids = rec.lines.mapped('salesperson_id')
                rec.salesperson_id = salesperson_ids[-1] if salesperson_ids else False
            else:
                rec.salesperson_id = False 

                



class PosOrderLine(models.Model):
    _inherit = 'pos.order.line'

    salesperson_id = fields.Many2one(comodel_name="hr.employee", string='Salesperson', index=True)

    @api.model
    def _load_pos_data_fields(self, config_id):
        params = super()._load_pos_data_fields(config_id)
        params += ['salesperson_id']
        return params
