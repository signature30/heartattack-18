# -*- coding: utf-8 -*-
from odoo import models, fields, api
import json

class PosTransferredOrder(models.Model):
    _name = 'pos.transferred.order'
    _description = 'POS Transferred Order'
    _order = 'create_date desc'

    name = fields.Char(string='Reference', required=True, default='New')
    source_session_id = fields.Many2one(
        'pos.session',
        string='Source Session',
        required=True,
        ondelete='cascade'
    )
    target_session_id = fields.Many2one(
        'pos.session',
        string='Target Session',
        required=True,
        ondelete='cascade'
    )
    customer_call_center_id = fields.Many2one(
        'customer.call.center',
        string='Customer'
    )
    order_data = fields.Text(
        string='Order Data',
        required=True,
        help='JSON data of the order to be transferred'
    )
    state = fields.Selection([
        ('hold', 'On Hold'),
        ('pending', 'Pending'),
        ('received', 'Received'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
        ('restored', 'Restored'),
    ], string='Status', default='pending', required=True)

    pos_order_id = fields.Many2one('pos.order', string='POS Order', ondelete='set null')

    partner_id = fields.Many2one('res.partner', string='Customer')
    partner_name = fields.Char(string='Customer Name')
    note = fields.Text(string='Note')
    date_order = fields.Datetime(string='Transfer Date', default=fields.Datetime.now)

    # Link to previous transferred order if this is an edit/re-transfer
    parent_transferred_order_id = fields.Many2one(
        'pos.transferred.order',
        string='Previous Transferred Order',
        help='If this is a re-transfer of an edited order, links to the original transferred order'
    )

    is_edit_cancelled = fields.Boolean(
        string='Cancelled by Edit',
        default=False,
        help='True if this order was cancelled because the call center edited and re-transferred it'
    )

    # New fields for kitchen pre-payment print dedup
    kitchen_prepaid_printed = fields.Boolean(
        string='Kitchen Printed Before Payment',
        default=False,
        copy=False,
        help='Set to true once the initial kitchen ticket was printed before payment.'
    )
    kitchen_prepaid_printed_at = fields.Datetime(
        string='Kitchen Prepaid Printed At',
        copy=False
    )

    # delivery_balance_assigned and assigned_delivery_person_id fields removed
    # Delivery balance functionality removed
    # Customer information from call center
    customer_name = fields.Char(string='Customer Name (Call Center)')
    customer_address = fields.Text(string='Customer Address (Call Center)')
    customer_mobile = fields.Char(string='Customer Mobile (Call Center)')
    customer_mobile2 = fields.Char(string='Customer Mobile 2 (Call Center)')
    cancel_reason = fields.Text(string='Cancel Reason')
    payment_method = fields.Selection([
        ('cash', 'Cash'),
        ('visa', 'Visa'),
    ], string='Payment Method', default='cash')
    customer_area_id = fields.Many2one(
        'customer.area',
        string='Customer Area (Call Center)',
        ondelete='set null'
    )
    customer_pos_config_id = fields.Many2one(
        'pos.config',
        string='Customer POS (Call Center)',
        ondelete='set null'
    )

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('pos.transferred.order') or 'New'
        return super(PosTransferredOrder, self).create(vals)

    def action_mark_kitchen_prepaid_printed(self):
        for rec in self:
            if rec.kitchen_prepaid_printed:
                continue

            rec.write({
                'kitchen_prepaid_printed': True,
                'kitchen_prepaid_printed_at': fields.Datetime.now(),
            })
        return True