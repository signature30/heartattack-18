# -*- coding: utf-8 -*-
from odoo import models, fields, api

class PosConfig(models.Model):
    _inherit = 'pos.config'

    is_call_center = fields.Boolean(
        string='Is Call Center',
        help='Enable this to show call center features in this Point of Sale'
    )

    edit_time_minutes = fields.Integer(
        string='Edit Time (Minutes)',
        default=20,
        help='Time window in minutes to allow editing transferred orders from call center'
    )

    auto_receive_orders = fields.Boolean(
        string='Auto Receive Transferred Orders',
        default=True,
        help='Automatically receive and send transferred orders to preparation'
    )

    order_check_interval = fields.Integer(
        string='Order Check Interval (seconds)',
        default=30,
        help='How often to check for new transferred orders (in seconds)'
    )

    is_delivery_active = fields.Boolean(string='Delivery Active')
    is_restaurant_active = fields.Boolean(string='Restaurant Active')
    service_amount = fields.Float(string='Amount')

    delivery_journal_id = fields.Many2one(
        'account.journal',
        string='Delivery Journal',
        help='Journal for delivery fee entries. If not set, will use the POS journal.',
        domain=[('type', '=', 'general')]
    )

    analytic_distribution = fields.Json(
        string='Analytic Distribution',
        help='Analytic distribution to be applied to delivery fee journal entries'
    )
    analytic_precision = fields.Integer(
        store=False,
        default=lambda self: self.env['decimal.precision'].precision_get("Percentage Analytic"),
    )

    @api.constrains('is_delivery_active', 'is_restaurant_active')
    def _check_service_active(self):
        for config in self:
            if config.is_delivery_active and config.is_restaurant_active:
                raise models.ValidationError("Only one of Delivery or Restaurant can be active.")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    is_call_center = fields.Boolean(related='pos_config_id.is_call_center', readonly=False)
    edit_time_minutes = fields.Integer(related='pos_config_id.edit_time_minutes', readonly=False)
    auto_receive_orders = fields.Boolean(related='pos_config_id.auto_receive_orders', readonly=False)
    order_check_interval = fields.Integer(related='pos_config_id.order_check_interval', readonly=False)
    is_delivery_active = fields.Boolean(related='pos_config_id.is_delivery_active', readonly=False)
    is_restaurant_active = fields.Boolean(related='pos_config_id.is_restaurant_active', readonly=False)
    service_amount = fields.Float(related='pos_config_id.service_amount', readonly=False)
    delivery_journal_id = fields.Many2one(related='pos_config_id.delivery_journal_id', readonly=False)
    analytic_distribution = fields.Json(related='pos_config_id.analytic_distribution', readonly=False)
    analytic_precision = fields.Integer(related='pos_config_id.analytic_precision', readonly=False)
