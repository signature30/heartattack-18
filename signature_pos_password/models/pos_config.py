from odoo import fields, models


class PosConfig(models.Model):
    _inherit = 'pos.config'

    # Line Discount Lock
    lock_line_discount = fields.Boolean(
        string='Lock Line Discount',
        default=False,
        help='Require password to apply discount on order lines'
    )
    lock_line_discount_password = fields.Char(
        string='Line Discount Password',
        help='Password required to apply line discounts'
    )

    # Delete Order Lock
    lock_delete_order = fields.Boolean(
        string='Lock Delete Order',
        default=False,
        help='Require password to delete an order'
    )
    lock_delete_order_password = fields.Char(
        string='Delete Order Password',
        help='Password required to delete orders'
    )

    # Global Discount Lock
    lock_global_discount = fields.Boolean(
        string='Lock Global Discount',
        default=False,
        help='Require password to apply global discount on orders'
    )
    lock_global_discount_password = fields.Char(
        string='Global Discount Password',
        help='Password required to apply global discounts'
    )

    # Close Session Lock
    lock_close_session = fields.Boolean(
        string='Lock Close Session',
        default=False,
        help='Require password to close POS session'
    )
    lock_close_session_password = fields.Char(
        string='Close Session Password',
        help='Password required to close POS sessions'
    )

    # Change Sign Lock (+/-)
    lock_change_sign = fields.Boolean(
        string='Lock Change Sign',
        default=False,
        help='Require password to change quantity sign (+/-)'
    )
    lock_change_sign_password = fields.Char(
        string='Change Sign Password',
        help='Password required to change quantity sign'
    )

    # Price Lock
    lock_price = fields.Boolean(
        string='Lock Price',
        default=False,
        help='Require password to change product price'
    )
    lock_price_password = fields.Char(
        string='Price Change Password',
        help='Password required to change product prices'
    )

    # Refund Lock
    lock_refund = fields.Boolean(
        string='Lock Refund',
        default=False,
        help='Require password to process refunds'
    )
    lock_refund_password = fields.Char(
        string='Refund Password',
        help='Password required to process refunds'
    )

    # Cash In/Out Lock
    lock_cashin_out = fields.Boolean(
        string='Lock Cash In/Out',
        default=False,
        help='Require password for cash in/out operations'
    )
    lock_cashin_out_password = fields.Char(
        string='Cash In/Out Password',
        help='Password required for cash in/out operations'
    )
