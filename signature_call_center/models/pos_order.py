# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging
import json
_logger = logging.getLogger(__name__)


class PosOrder(models.Model):
    _inherit = 'pos.order'

    is_transferred = fields.Boolean(
        string='Is Transferred Order',
        help='Indicates if this order was transferred from call center'
    )

    source_pos_config_id = fields.Many2one(
        'pos.config',
        string='Source POS',
        help='The POS from which this order was transferred',
        ondelete='set null',
        store=True,
        copy=False
    )

    customer_call_center_id = fields.Many2one(
        'customer.call.center',
        string='Call Center Customer',
        ondelete='set null',
        store=True,
        copy=False
    )

    transfer_note = fields.Text(string='Transfer Note')
    cancel_reason = fields.Text(string='Cancel Reason', readonly=True)
    # Customer information from call center
    customer_name = fields.Char(string='Customer Name (Call Center)')
    customer_address = fields.Text(string='Customer Address (Call Center)')
    customer_mobile = fields.Char(string='Customer Mobile (Call Center)')
    customer_mobile2 = fields.Char(string='Customer Mobile 2 (Call Center)')
    customer_area_id = fields.Many2one(
        'customer.area',
        string='Customer Area (Call Center)',
        ondelete='set null'
    )
    customer_area_name = fields.Char(related="customer_area_id.name")
    customer_delivery_fees = fields.Float(related="customer_area_id.delivery_fees")
    customer_pos_config_id = fields.Many2one(
        'pos.config',
        string='Customer POS (Call Center)',
        ondelete='set null'
    )

    delivery_order_type = fields.Char(string='Delivery Type', readonly=True, copy=False)
    payment_method = fields.Selection([
        ('cash', 'Cash'),
        ('visa', 'Visa'),
    ], string='Payment Method', default='cash', copy=False)

    transferred_order_id = fields.Many2one(
        'pos.transferred.order',
        string='Transferred Order',
        help='Link to the transferred order record',
        readonly=False,
        copy=False,
        ondelete='set null',
        store=True
    )

    @api.model
    def _order_fields(self, ui_order):
        fields = super(PosOrder, self)._order_fields(ui_order)

        if 'session_id' in ui_order and not fields.get('company_id'):
            session = self.env['pos.session'].browse(ui_order['session_id'])
            if session and session.config_id:
                fields['company_id'] = session.config_id.company_id.id

        if 'transferred_order_id' in ui_order:
            transferred_order_id = ui_order.get('transferred_order_id')
            if transferred_order_id:
                fields['transferred_order_id'] = transferred_order_id

        if 'delivery_order_type' in ui_order:
            fields['delivery_order_type'] = ui_order.get('delivery_order_type', '')

        if 'payment_method' in ui_order:
            fields['payment_method'] = ui_order.get('payment_method', 'cash') or 'cash'

        if 'customer_name' in ui_order:
            fields['customer_name'] = ui_order.get('customer_name', '')
            fields['customer_address'] = ui_order.get('customer_address', '')
            fields['customer_mobile'] = ui_order.get('customer_mobile', '')
            fields['customer_mobile2'] = ui_order.get('customer_mobile2', '')

            # Fallback: if UI didn't send customer_mobile2, pull it from pos.transferred.order
            if not fields.get('customer_mobile2'):
                transferred_id = ui_order.get('transferred_order_id')
                if transferred_id and isinstance(transferred_id, int):
                    try:
                        transferred = self.env['pos.transferred.order'].browse(transferred_id)
                        if transferred.exists() and transferred.customer_mobile2:
                            fields['customer_mobile2'] = transferred.customer_mobile2
                    except Exception:
                        pass
            fields['customer_area_name'] = ui_order.get('customer_area_name', '')
            fields['customer_delivery_fees'] = ui_order.get('customer_delivery_fees', '')

            customer_area_id = ui_order.get('customer_area_id', False)
            customer_pos_config_id = ui_order.get('customer_pos_config_id', False)

            if isinstance(customer_area_id, dict):
                fields['customer_area_id'] = json.dumps(customer_area_id)
            else:
                fields['customer_area_id'] = customer_area_id

            if isinstance(customer_pos_config_id, dict):
                fields['customer_pos_config_id'] = json.dumps(customer_pos_config_id)
            else:
                fields['customer_pos_config_id'] = customer_pos_config_id
        return fields

    def action_pos_order_paid(self):
        """Override to update transferred order status when POS order is paid"""

        res = super(PosOrder, self).action_pos_order_paid()
        for order in self:
            if order.transferred_order_id:
                # Update transferred status to paid
                if order.transferred_order_id.state != 'paid':
                    order.transferred_order_id.write({
                        'state': 'paid',
                        'pos_order_id': order.id
                    })
        return res

    @api.model
    def sync_from_ui(self, orders):
        """Override to update transferred links/status and trigger transferred kitchen print at the correct backend timing"""
        result = super(PosOrder, self).sync_from_ui(orders)

        for order_data in orders:
            try:
                transferred_order_id = order_data.get('transferred_order_id')

                # Logic to handle falsy transferred_order_id that might be 'false' string or 0
                if transferred_order_id in [False, 'false', 'False', 0, '0', None]:
                    transferred_order_id = False
                elif isinstance(transferred_order_id, str) and transferred_order_id.isdigit():
                    transferred_order_id = int(transferred_order_id)

                if not transferred_order_id:
                    continue

                # 1. Try to find order by UUID (standard Odoo way)
                uuid = order_data.get('uuid')
                pos_order = None

                if uuid and 'uuid' in self._fields:
                    pos_order = self.search([('uuid', '=', uuid)], limit=1)

                # 2. If not found, try by POS Reference (Name) - VERY RELIABLE
                if not pos_order:
                    pos_reference = order_data.get('name')
                    if pos_reference:
                        pos_order = self.search([('pos_reference', '=', pos_reference)], limit=1)

                # 3. Last resort: search by transferred_order_id
                if not pos_order:
                    pos_order = self.search([('transferred_order_id', '=', transferred_order_id)], limit=1)

                if not pos_order:
                    _logger.warning(
                        f"[SYNC_FROM_UI] ❌ Could not find POS order for transferred_order_id={transferred_order_id}"
                    )
                    _logger.warning(
                        f"[SYNC_FROM_UI]    Tried: UUID={uuid}, pos_reference={order_data.get('name')}, "
                        f"transferred_order_id={transferred_order_id}"
                    )
                    continue

                transferred_order = self.env['pos.transferred.order'].browse(transferred_order_id).exists()
                if not transferred_order:
                    _logger.warning(f"[SYNC_FROM_UI] ⚠ Transferred order not found for ID={transferred_order_id}")
                    continue

                # Heal missing reverse links / missing customer mirror fields
                update_vals = {}
                if not pos_order.transferred_order_id:
                    update_vals['transferred_order_id'] = transferred_order_id

                if not pos_order.customer_mobile2 and transferred_order.customer_mobile2:
                    update_vals['customer_mobile2'] = transferred_order.customer_mobile2

                if update_vals:
                    pos_order.write(update_vals)

                # Keep transferred order linked back to the real POS order as soon as we know it
                transferred_updates = {}
                if transferred_order.pos_order_id.id != pos_order.id:
                    transferred_updates['pos_order_id'] = pos_order.id

                if pos_order.state in ('paid', 'done', 'invoiced'):
                    if transferred_order.state != 'paid':
                        transferred_updates['state'] = 'paid'
                elif pos_order.state == 'cancel':
                    if transferred_order.state != 'cancelled':
                        transferred_updates['state'] = 'cancelled'

                if transferred_updates:
                    transferred_order.write(transferred_updates)

                # IMPORTANT:
                # Trigger the initial transferred kitchen/prep print only here,
                # once the backend POS order definitely exists and is linked.
                # This avoids the frontend race where GatePrint is called before
                # transferred_order.pos_order_id / pos_order.transferred_order_id are ready.
                if (
                    not transferred_order.kitchen_prepaid_printed
                    and pos_order.state not in ('cancel',)
                    and hasattr(pos_order, '_gate_print_kitchen_and_prep')
                ):
                    _logger.warning(
                        "[SYNC_FROM_UI] PRINT_TRANSFERRED_INITIAL pos_order=%s id=%s transferred_order_id=%s",
                        pos_order.name,
                        pos_order.id,
                        transferred_order.id,
                    )

                    pos_order._gate_print_kitchen_and_prep()

                    transferred_order.write({
                        'kitchen_prepaid_printed': True,
                        'kitchen_prepaid_printed_at': pos_order.date_order or pos_order.create_date or fields.Datetime.now(),
                        'pos_order_id': pos_order.id,
                    })

                    _logger.warning(
                        "[SYNC_FROM_UI] MARKED_TRANSFERRED_INITIAL pos_order=%s id=%s transferred_order_id=%s",
                        pos_order.name,
                        pos_order.id,
                        transferred_order.id,
                    )

            except Exception as e:
                _logger.error(f"[DELIVERY BALANCE] Error processing order sync: {e}")

        return result


