# -*- coding: utf-8 -*-
from odoo import models, fields, api

class CustomerArea(models.Model):
    _name = 'customer.area'
    _description = 'Customer Area'
    _rec_name = 'name'
    
    name = fields.Char(string='Area Name', required=True)
    pos_config_id = fields.Many2one(
        'pos.config',
        string='Point of Sales'
    )
    pickup_pos_config_id = fields.Many2one(
        'pos.config',
        string='Pickup Point of Sales'
    )
    product_id = fields.Many2one(
        'product.product',
        string='Service Product',
        domain=[('type', '=', 'service')],
        help='Product to be added as a service line (e.g., Delivery Fees)'
    )
    delivery_fees = fields.Float(string='Delivery Fees')
    delivery_amount = fields.Float(
        string='Delivery Amount',
        compute='_compute_amounts',
        store=True,
        readonly=True
    )
    restaurant_amount = fields.Float(
        string='Restaurant Amount',
        compute='_compute_amounts',
        store=True,
        readonly=True
    )
    account_id = fields.Many2one('account.account', string='Account')

    @api.depends('pos_config_id.service_amount', 'pos_config_id.is_restaurant_active', 'pos_config_id.is_delivery_active', 'delivery_fees')
    def _compute_amounts(self):
        for record in self:
            # Default values
            record.restaurant_amount = 0.0
            record.delivery_amount = 0.0

            if not record.pos_config_id:
                continue

            config = record.pos_config_id
            fees = record.delivery_fees or 0.0

            if config.is_restaurant_active:
                record.restaurant_amount = config.service_amount
                record.delivery_amount = fees - config.service_amount
            elif config.is_delivery_active:
                record.delivery_amount = config.service_amount
                record.restaurant_amount = fees - config.service_amount

    @api.depends('name')
    def _compute_display_name(self):
        for record in self:
            record.display_name = record.name or ''