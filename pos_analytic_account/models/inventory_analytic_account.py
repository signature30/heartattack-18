# -*- coding: utf-8 -*-

from odoo import api, fields, models, _


class InventoryAnalyticAccount(models.Model):
    _name = 'inventory.analytic.account'
    _description = 'Inventory Analytic Account'

    name = fields.Char(
        string='Description',
        compute="_compute_name",
        store=True,
    )

    location_id = fields.Many2one(
        comodel_name='stock.location',
        string='Location',
        domain=[('scrap_location', '=', True)],
        help="Select the scrap location",
        required=True, 
    )

    account_id = fields.Many2one(
        comodel_name='account.account',
        string='Account',
        required=True, 
    )

    scrap_analytic_account_id = fields.Many2one(
        comodel_name='account.analytic.account',
        string='Analytic Distribution',
        required=True, 
    )



    @api.depends('location_id')
    def _compute_name(self):
        for record in self:
            record.name = f"{record.location_id.display_name} - {record.account_id.name}"   