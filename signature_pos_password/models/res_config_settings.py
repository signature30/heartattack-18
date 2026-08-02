from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Line Discount Lock
    pos_lock_line_discount = fields.Boolean(
        string='Lock Line Discount',
        related='pos_config_id.lock_line_discount',
        readonly=False,
        help='Require password to apply discount on order lines'
    )
    pos_lock_line_discount_password = fields.Char(
        string='Line Discount Password',
        related='pos_config_id.lock_line_discount_password',
        readonly=False,
        help='Password required to apply line discounts'
    )

    # Delete Order Lock
    pos_lock_delete_order = fields.Boolean(
        string='Lock Delete Order',
        related='pos_config_id.lock_delete_order',
        readonly=False,
        help='Require password to delete an order'
    )
    pos_lock_delete_order_password = fields.Char(
        string='Delete Order Password',
        related='pos_config_id.lock_delete_order_password',
        readonly=False,
        help='Password required to delete orders'
    )

    # Global Discount Lock
    pos_lock_global_discount = fields.Boolean(
        string='Lock Global Discount',
        related='pos_config_id.lock_global_discount',
        readonly=False,
        help='Require password to apply global discount on orders'
    )
    pos_lock_global_discount_password = fields.Char(
        string='Global Discount Password',
        related='pos_config_id.lock_global_discount_password',
        readonly=False,
        help='Password required to apply global discounts'
    )

    # Close Session Lock
    pos_lock_close_session = fields.Boolean(
        string='Lock Close Session',
        related='pos_config_id.lock_close_session',
        readonly=False,
        help='Require password to close POS session'
    )
    pos_lock_close_session_password = fields.Char(
        string='Close Session Password',
        related='pos_config_id.lock_close_session_password',
        readonly=False,
        help='Password required to close POS sessions'
    )

    # Change Sign Lock (+/-)
    pos_lock_change_sign = fields.Boolean(
        string='Lock Change Sign',
        related='pos_config_id.lock_change_sign',
        readonly=False,
        help='Require password to change quantity sign (+/-)'
    )
    pos_lock_change_sign_password = fields.Char(
        string='Change Sign Password',
        related='pos_config_id.lock_change_sign_password',
        readonly=False,
        help='Password required to change quantity sign'
    )

    # Price Lock
    pos_lock_price = fields.Boolean(
        string='Lock Price',
        related='pos_config_id.lock_price',
        readonly=False,
        help='Require password to change product price'
    )
    pos_lock_price_password = fields.Char(
        string='Price Change Password',
        related='pos_config_id.lock_price_password',
        readonly=False,
        help='Password required to change product prices'
    )

    # Refund Lock
    pos_lock_refund = fields.Boolean(
        string='Lock Refund',
        related='pos_config_id.lock_refund',
        readonly=False,
        help='Require password to process refunds'
    )
    pos_lock_refund_password = fields.Char(
        string='Refund Password',
        related='pos_config_id.lock_refund_password',
        readonly=False,
        help='Password required to process refunds'
    )

    # Cash In/Out Lock
    pos_lock_cashin_out = fields.Boolean(
        string='Lock Cash In/Out',
        related='pos_config_id.lock_cashin_out',
        readonly=False,
        help='Require password for cash in/out operations'
    )
    pos_lock_cashin_out_password = fields.Char(
        string='Cash In/Out Password',
        related='pos_config_id.lock_cashin_out_password',
        readonly=False,
        help='Password required for cash in/out operations'
    )
