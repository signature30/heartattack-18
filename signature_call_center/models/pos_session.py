# -*- coding: utf-8 -*-
from odoo import models, fields, api
from collections import defaultdict
import json
import logging

_logger = logging.getLogger(__name__)


class PosSession(models.Model):
    _inherit = 'pos.session'

    @api.model
    def transfer_order_to_session(self, session_id, order_data, customer_data, current_session, old_transferred_order_id=None):
        """Transfer an order to another POS session"""

        try:

            target_session = self.browse(session_id)
            if not target_session or target_session.state != 'opened':
                return {'success': False, 'error': 'Target session is not open'}

            # Get source session (current session)
            source_session = current_session
            if not source_session:
                return {'success': False, 'error': 'No active source session found'}

            # Prepare partner data
            partner_id = order_data.get('partner_id', False)
            partner_name = 'Walk-in Customer'

            # Get customer_call_center_id from customer_data
            customer_call_center_id = False
            if customer_data:
                customer_call_center_id = customer_data.get('id', False)


            # Auto-create/link partner from customer_call_center if needed
            if customer_call_center_id and not partner_id:
                call_center_customer = self.env['customer.call.center'].browse(customer_call_center_id)
                if call_center_customer:
                    # Check if this call center customer has a linked partner
                    if call_center_customer.partner_id:
                        partner_id = call_center_customer.partner_id.id
                        partner_name = call_center_customer.partner_id.name
                    else:
                        # Create a new partner for this call center customer
                        partner_vals = {
                            'name': call_center_customer.customer_name,
                            'phone': call_center_customer.mobile,
                            'street': call_center_customer.address or '',
                            'customer_rank': 1,
                        }
                        new_partner = self.env['res.partner'].create(partner_vals)
                        partner_id = new_partner.id
                        partner_name = new_partner.name

                        # Link the partner back to the call center customer
                        call_center_customer.write({'partner_id': partner_id})

            # Use order partner if still no partner from call center
            if not partner_id:
                partner_id = order_data.get('partner_id', False)
                if partner_id:
                    partner = self.env['res.partner'].browse(partner_id)
                    partner_name = partner.name if partner else 'Walk-in Customer'
            # Extract customer information from customer_data
            customer_name = customer_data.get('customer_name', '') if customer_data else ''
            customer_area_id = False
            customer_pos_config_id = False
            customer_mobile2 = ''

            # Use route_index to pick address/area/mobile from the correct route
            route_index = int(order_data.get('route_index', 1)) if order_data else 1

            if route_index == 2:
                customer_address = (customer_data.get('address2', '') or customer_data.get('address', '')) if customer_data else ''
                # Route 2: primary phone is mobile2, secondary is mobile
                customer_mobile = (customer_data.get('mobile2', '') or customer_data.get('mobile', '')) if customer_data else ''
                customer_mobile2 = customer_data.get('mobile', '') if customer_data else ''
            else:
                customer_address = customer_data.get('address', '') if customer_data else ''
                # Route 1: primary phone is mobile, secondary is mobile2
                customer_mobile = customer_data.get('mobile', '') if customer_data else ''
                customer_mobile2 = customer_data.get('mobile2', '') if customer_data else ''

            if customer_data:
                # Extract area_id based on route
                if route_index == 2:
                    area_id_raw = customer_data.get('area2_id', False) or customer_data.get('area_id', False)
                else:
                    area_id_raw = customer_data.get('area_id', False)
                if area_id_raw:
                    customer_area_id = area_id_raw[0] if isinstance(area_id_raw, (list, tuple)) else area_id_raw

                # Extract pos_config_id
                pos_config_id_raw = customer_data.get('pos_config_id', False)
                if pos_config_id_raw:
                    customer_pos_config_id = pos_config_id_raw[0] if isinstance(pos_config_id_raw, (list, tuple)) else pos_config_id_raw



            # Prepare create values
            create_vals = {
                'source_session_id': source_session,
                'target_session_id': target_session.id,
                'customer_call_center_id': customer_call_center_id,
                'order_data': json.dumps(order_data),
                'partner_id': partner_id,
                'partner_name': partner_name,
                'note': order_data.get('note', ''),
                'state': 'pending',
                # Customer fields
                'customer_name': customer_name,
                'customer_address': customer_address,
                'customer_mobile': customer_mobile,
                'customer_mobile2': customer_mobile2,
                'customer_area_id': customer_area_id,
                'customer_pos_config_id': customer_pos_config_id,
                'payment_method': order_data.get('payment_method', 'cash') or 'cash',
            }


            # If this is a re-transfer of an edited order, link to the parent and cancel the old one
            if old_transferred_order_id:
                old_order = self.env['pos.transferred.order'].browse(old_transferred_order_id)
                if old_order and old_order.state in ['pending', 'received']:
                    # Link to the parent transferred order
                    create_vals['parent_transferred_order_id'] = old_transferred_order_id
                    # Cancel the old transferred order and mark it as edit-cancelled
                    # Do NOT cancel the pos.order in the receiving POS — the frontend
                    # processTransferredOrder edit flow will update it in-place via the new Y record.
                    old_order.write({'state': 'cancelled', 'is_edit_cancelled': True})
                    # # Also cancel any associated pos.order at the receiving POS (was already loaded/draft)
                    # pos_orders = self.env['pos.order'].search([
                    #     ('transferred_order_id', '=', old_transferred_order_id),
                    #     ('state', 'not in', ('cancel', 'done', 'invoiced'))
                    # ])
                    # for pos_order in pos_orders:
                    #     try:
                    #         pos_order.write({'state': 'cancel'})
                    #         # Notify receiving POS frontend to refresh KDS/order list
                    #         if pos_order.config_id and pos_order.config_id.current_session_id:
                    #             pos_order.config_id.notify_synchronisation(
                    #                 pos_order.config_id.current_session_id.id,
                    #                 self.env.context.get('login_number', 0)
                    #             )
                    #     except Exception as e:
                    #         _logger.warning(f"[EDIT ORDER] Failed to cancel pos.order {pos_order.name}: {str(e)}")

            # Create transferred order record
            transferred_order = self.env['pos.transferred.order'].create(create_vals)

            return {
                'success': True,
                'transferred_order_id': transferred_order.id,
                'message': 'Order transferred successfully'
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def get_target_pos_pricelist_data(self, pricelist_id, config_id):
        """Load pricelist and its items data for a target POS config.

        Called from the call center POS frontend when the user selects an address
        that maps to a target POS with a different pricelist. Returns the pricelist
        and its items in loadData format so they can be used to update order prices.
        """
        if not pricelist_id:
            return {}

        try:
            pricelist = self.env['product.pricelist'].browse(pricelist_id)
            if not pricelist.exists():
                return {}

            pricelist_fields = self.env['product.pricelist']._load_pos_data_fields(config_id)
            item_fields = self.env['product.pricelist.item']._load_pos_data_fields(config_id)

            pricelist_data = pricelist.read(pricelist_fields, load=False)

            items = self.env['product.pricelist.item'].search([
                ('pricelist_id', '=', pricelist_id)
            ])
            items_data = items.read(item_fields, load=False)

            return {
                'product.pricelist': pricelist_data,
                'product.pricelist.item': items_data,
            }
        except Exception as e:
            _logger.error(f"[PRICELIST] Failed to load target POS pricelist data: {str(e)}")
            return {}

    @api.model
    def get_received_orders(self, session_id):
        """Get pending transferred orders for a session"""
        try:
            session = self.browse(session_id)
            if not session:
                return []

            # Get pending transferred orders for this session
            transferred_orders = self.env['pos.transferred.order'].search([
                ('target_session_id', '=', session_id),
                ('state', '=', 'pending')
            ], order='create_date desc')

            result = []
            for order in transferred_orders:
                order_data = json.loads(order.order_data) if order.order_data else {}
                # Get Delivery Info from Area
                delivery_product_id = False
                delivery_fees = 0.0
                delivery_amount = 0.0
                if order.customer_call_center_id and order.customer_call_center_id.area_id:
                    area = order.customer_call_center_id.area_id
                    if area.product_id:
                        delivery_product_id = area.product_id.id
                    delivery_fees = area.delivery_fees or 0.0  # Full amount shown in order (20 LE)
                    delivery_amount = area.delivery_amount or 0.0  # Amount for delivery balance (10 LE)

                # Convert lines from dict to array
                lines = order_data.get('lines', {})
                if isinstance(lines, dict):
                    # Lines is stored as a dict with UUIDs as keys, convert to array
                    lines = list(lines.values())
                elif not isinstance(lines, list):
                    lines = []

                result.append({
                    'id': order.id,
                    'name': order.name,
                    # Do NOT send partner_id to receiving POS - customer should always be blank
                    'partner_name': order.partner_name,
                    'date_order': order.date_order.isoformat() if order.date_order else False,
                    'note': order.note,
                    'lines': lines,
                    'parent_transferred_order_id': order.parent_transferred_order_id.id if order.parent_transferred_order_id else False,
                    'delivery_product_id': delivery_product_id,
                    'delivery_fees': delivery_fees,  # Full amount for order line (20 LE)
                    'delivery_amount': delivery_amount,  # Amount for delivery balance (10 LE)
                    # Customer fields
                    'customer_name': order.customer_name or '',
                    'customer_address': order.customer_address or '',
                    'customer_mobile': order.customer_mobile or '',
                    'customer_mobile2': order.customer_mobile2 or '',
                    'customer_area_id': order.customer_area_id.id if order.customer_area_id else False,
                    'customer_pos_config_id': order.customer_pos_config_id.id if order.customer_pos_config_id else False,
                    'customer_call_center_id': order.customer_call_center_id.id if order.customer_call_center_id else False,
                    'source_pos_config_id': order.source_session_id.config_id.id if order.source_session_id and order.source_session_id.config_id else False,
                    'payment_method': order.payment_method or 'cash',
                })


            return result

        except Exception as e:
            return []

    @api.model
    def mark_order_as_received(self, transferred_order_id):
        """Mark a transferred order as received

        Note: Delivery balance is NOT assigned here anymore.
        It will be assigned when the cashier assigns a delivery person to the order
        via assign_delivery_person_to_order()
        """

        try:
            order = self.env['pos.transferred.order'].browse(transferred_order_id)
            if order:
                order.write({'state': 'received'})
                return {'success': True}
            return {'success': False, 'error': 'Order not found'}
        except Exception as e:
            _logger.error(f"[ORDER RECEIVED] Error in mark_order_as_received: {str(e)}")
            return {'success': False, 'error': str(e)}

    # assign_delivery_person_to_order method removed - delivery balance functionality removed

    @api.model
    def get_editable_transferred_orders(self, session_id):
        """Get transferred orders that can be edited by call center within time window"""
        try:
            from datetime import datetime, timedelta

            session = self.browse(session_id)
            if not session or not session.config_id.is_call_center:
                return []

            # Get edit time window in minutes
            edit_time_minutes = session.config_id.edit_time_minutes or 20

            # Calculate time threshold
            threshold = datetime.now() - timedelta(minutes=edit_time_minutes)

            # Find orders that:
            # 1. Were transferred FROM this call center session (or any session from this call center POS)
            # 2. Were created within the edit time window
            # 3. Are in 'pending' or 'received' state (not cancelled or paid)
            transferred_orders = self.env['pos.transferred.order'].search([
                ('source_session_id.config_id', '=', session.config_id.id),
                ('create_date', '>=', threshold),
                ('state', 'in', ['pending', 'received'])  # Exclude 'paid' and 'cancelled'
            ], order='create_date desc')

            result = []
            for order in transferred_orders:
                order_data = json.loads(order.order_data) if order.order_data else {}

                # Get customer call center info
                customer_call_center_name = ''
                customer_call_center_mobile = ''
                if order.customer_call_center_id:
                    customer_call_center_name = order.customer_call_center_id.customer_name or ''
                    customer_call_center_mobile = order.customer_call_center_id.mobile or ''

                # Convert lines from dict to array
                lines = order_data.get('lines', {})
                if isinstance(lines, dict):
                    # Lines is stored as a dict with UUIDs as keys, convert to array
                    lines = list(lines.values())
                elif not isinstance(lines, list):
                    lines = []

                result.append({
                    'id': order.id,
                    'name': order.name,
                    'partner_id': order.partner_id.id if order.partner_id else False,
                    'partner_name': order.partner_name,
                    'date_order': order.date_order.isoformat() if order.date_order else False,
                    'note': order.note,
                    'lines': lines,
                    'delivery_order_type': order_data.get('delivery_order_type', ''),
                    'customer_call_center_id': order.customer_call_center_id.id if order.customer_call_center_id else False,
                    'customer_call_center_name': customer_call_center_name,
                    'customer_call_center_mobile': customer_call_center_mobile,
                    'customer_mobile': order.customer_mobile or '',
                    'customer_mobile2': order.customer_mobile2 or '',
                    'target_pos_name': order.target_session_id.config_id.name if order.target_session_id and order.target_session_id.config_id else '',
                    'state': order.state,
                    'payment_method': order.payment_method or 'cash',
                })

            return result

        except Exception as e:
            return []

    @api.model
    def get_tracked_transferred_orders(self, session_id):
        """Get all transferred orders from this call center for tracking"""

        try:
            session = self.browse(session_id)
            if not session or not session.config_id.is_call_center:
                return []

            # Find all orders transferred FROM this call center
            # Exclude orders that were canceled because of an edit (replaced by a newer transfer)
            transferred_orders = self.env['pos.transferred.order'].search([
                ('source_session_id.config_id', '=', session.config_id.id),
                ('is_edit_cancelled', '=', False),
                ('state', '!=', 'restored'),
            ], order='create_date desc')

            result = []
            for order in transferred_orders:
                order_data = json.loads(order.order_data) if order.order_data else {}

                # Convert lines from dict to array if needed
                lines = order_data.get('lines', {})
                if isinstance(lines, dict):
                    lines = list(lines.values())
                elif not isinstance(lines, list):
                    lines = []

                # Calculate total amount and enrich lines with product names
                amount_total = 0.0
                for line in lines:
                    # Get product name if product_id exists
                    if 'product_id' in line and line['product_id']:
                        try:
                            product_id = line['product_id']
                            if isinstance(product_id, list) and len(product_id) > 0:
                                # product_id is [id, name] format
                                line['product_name'] = product_id[1] if len(product_id) > 1 else 'Unknown Product'
                            elif isinstance(product_id, int):
                                # product_id is just the ID, need to fetch name
                                product = self.env['product.product'].browse(product_id)
                                line['product_name'] = product.display_name if product else 'Unknown Product'
                        except:
                            line['product_name'] = line.get('full_product_name', 'Unknown Product')
                    else:
                        line['product_name'] = line.get('full_product_name', 'Unknown Product')

                    line_total = line.get('qty', 0) * line.get('price_unit', 0)
                    discount = line.get('discount', 0)
                    line_total = line_total * (1 - discount / 100)
                    amount_total += line_total

                # Get target config name
                target_config_name = ''
                target_session_name = ''
                if order.target_session_id:
                    target_session_name = order.target_session_id.name
                    if order.target_session_id.config_id:
                        target_config_name = order.target_session_id.config_id.name

                # Convert UTC datetime to ISO format with 'Z' suffix for proper JavaScript parsing
                create_date_str = False
                if order.create_date:
                    # Odoo stores datetime in UTC, add 'Z' suffix to indicate UTC timezone
                    create_date_str = order.create_date.isoformat() + 'Z'

                date_order_str = False
                if order.date_order:
                    date_order_str = order.date_order.isoformat() + 'Z'

                # Get driver (partner assigned to the POS order in receiving POS)
                driver_name = ''
                driver_phone = ''
                if order.pos_order_id and order.pos_order_id.partner_id:
                    driver_partner = order.pos_order_id.partner_id
                    driver_name = driver_partner.name or ''
                    driver_phone = driver_partner.phone or driver_partner.mobile or ''

                branch_tracking_number = ''
                daily_branch_tracking_number = ''
                linked_pos_order = order.pos_order_id
                if not linked_pos_order:
                    linked_pos_order = self.env['pos.order'].search(
                        [('transferred_order_id', '=', order.id)], limit=1
                    )
                if linked_pos_order:
                    btn = linked_pos_order.branch_tracking_number
                    dbtn = linked_pos_order.daily_branch_tracking_number
                    branch_tracking_number = str(btn) if btn else ''
                    daily_branch_tracking_number = str(dbtn) if dbtn else ''

                result.append({
                    'id': order.id,
                    'name': order.name,
                    'state': order.state,
                    'date_order': date_order_str,
                    'create_date': create_date_str,
                    'customer_name': order.customer_name or '',
                    'customer_mobile': order.customer_mobile or '',
                    'customer_mobile2': order.customer_mobile2 or '',
                    'customer_address': order.customer_address or '',
                    'target_session_name': target_session_name,
                    'target_config_name': target_config_name,
                    'amount_total': amount_total,
                    'line_count': len(lines),
                    'lines': lines,
                    'note': order.note or '',
                    'driver_name': driver_name,
                    'driver_phone': driver_phone,
                    'branch_tracking_number': branch_tracking_number,
                    'daily_branch_tracking_number': daily_branch_tracking_number,
                    'delivery_order_type': order_data.get('delivery_order_type', ''),
                    'payment_method': order.payment_method or 'cash',
                })

            return result

        except Exception as e:
            _logger.error(f"[TRACK ORDERS] Error in get_tracked_transferred_orders: {str(e)}")
            return []

    @api.model
    def get_cancelled_transferred_orders(self, transferred_order_ids):
        """Check which transferred orders are cancelled

        Args:
            transferred_order_ids: List of transferred order IDs to check

        Returns:
            List of IDs that are in 'cancelled' state
        """
        if not transferred_order_ids:
            return []

        cancelled_orders = self.env['pos.transferred.order'].search([
            ('id', 'in', transferred_order_ids),
            ('state', '=', 'cancelled'),
            ('is_edit_cancelled', '=', False),
        ])

        return cancelled_orders.ids

    @api.model
    def cancel_transferred_order(self, transferred_order_id, session_id, cancel_reason=''):
        """Cancel a transferred order if eligible"""

        try:
            from datetime import datetime, timedelta

            session = self.browse(session_id)
            if not session or not session.config_id.is_call_center:
                return {'success': False, 'error': 'Invalid session'}

            order = self.env['pos.transferred.order'].browse(transferred_order_id)
            if not order:
                return {'success': False, 'error': 'Order not found'}

            # Validate: Order must be from this call center
            if order.source_session_id.config_id.id != session.config_id.id:
                return {
                    'success': False,
                    'error': 'You can only cancel orders from your own call center'
                }

            # Validate: Must be pending or received
            if order.state not in ['pending', 'received']:
                if order.state == 'cancelled':
                    return {'success': False, 'error': 'Order is already cancelled'}
                elif order.state == 'paid':
                    return {'success': False, 'error': 'Order is already paid and cannot be cancelled'}
                else:
                    return {'success': False, 'error': f'Order in state "{order.state}" cannot be cancelled'}

            # Validate: Must be within time window
            edit_time_minutes = session.config_id.edit_time_minutes or 20
            threshold = datetime.now() - timedelta(minutes=edit_time_minutes)

            if order.create_date < threshold:
                return {
                    'success': False,
                    'error': f'Order is too old to cancel (edit window: {edit_time_minutes} minutes)'
                }

            # All validations passed - cancel the transferred order
            order.write({'state': 'cancelled', 'cancel_reason': cancel_reason or ''})

            # Also cancel the associated POS order at the receiving location (for KDS tracking)
            pos_orders = self.env['pos.order'].search([('transferred_order_id', '=', order.id)])
            if pos_orders:
                for pos_order in pos_orders:
                    if pos_order.state != 'cancel':
                        try:
                            pos_order.write({'state': 'cancel', 'cancel_reason': cancel_reason or ''})

                            # Manually trigger synchronisation to notify the POS frontend/KDS
                            # This is what action_pos_order_cancel() does internally
                            if pos_order.config_id and pos_order.config_id.current_session_id:
                                pos_order.config_id.notify_synchronisation(
                                    pos_order.config_id.current_session_id.id,
                                    self.env.context.get('login_number', 0)
                                )
                            else:
                                _logger.warning(f"[CANCEL ORDER] No active session found for config {pos_order.config_id.name if pos_order.config_id else 'None'}")
                                
                        except Exception as e:
                            _logger.warning(f"[CANCEL ORDER] Failed to cancel POS order {pos_order.name}: {str(e)}")

            # Notify KDS (preparation display) to remove the cancelled orders
            try:
                PrepOrder = self.env['pos_preparation_display.order']
                for pos_order in pos_orders:
                    try:
                        PrepOrder.process_order(pos_order.id, cancelled=True)
                    except Exception as e:
                        _logger.warning(f"[CANCEL ORDER] Failed to update KDS for pos.order {pos_order.id}: {str(e)}")
            except KeyError:
                pass  # pos_preparation_display not installed

            return {'success': True}

        except Exception as e:
            _logger.error(f"[CANCEL ORDER] Error: {str(e)}")
            return {'success': False, 'error': str(e)}

    @api.model
    def hold_order(self, session_id, order_data, customer_data):
        """Put an order on hold without transferring to a receiving POS"""
        try:
            source_session = self.browse(session_id)
            if not source_session or source_session.state != 'opened':
                return {'success': False, 'error': 'Invalid session'}

            customer_call_center_id = customer_data.get('id', False) if customer_data else False
            customer_name = customer_data.get('customer_name', '') if customer_data else ''
            route_index = int(order_data.get('route_index', 1)) if order_data else 1

            if route_index == 2:
                customer_address = (customer_data.get('address2', '') or customer_data.get('address', '')) if customer_data else ''
                customer_mobile = (customer_data.get('mobile2', '') or customer_data.get('mobile', '')) if customer_data else ''
                customer_mobile2 = customer_data.get('mobile', '') if customer_data else ''
            else:
                customer_address = customer_data.get('address', '') if customer_data else ''
                customer_mobile = customer_data.get('mobile', '') if customer_data else ''
                customer_mobile2 = customer_data.get('mobile2', '') if customer_data else ''

            customer_area_id = False
            if customer_data:
                area_id_raw = customer_data.get('area2_id', False) if route_index == 2 else customer_data.get('area_id', False)
                if not area_id_raw:
                    area_id_raw = customer_data.get('area_id', False)
                if area_id_raw:
                    customer_area_id = area_id_raw[0] if isinstance(area_id_raw, (list, tuple)) else area_id_raw

            hold_order = self.env['pos.transferred.order'].create({
                'source_session_id': source_session.id,
                'target_session_id': source_session.id,  # Self-reference for hold orders
                'customer_call_center_id': customer_call_center_id,
                'order_data': json.dumps(order_data),
                'state': 'hold',
                'customer_name': customer_name,
                'customer_address': customer_address,
                'customer_mobile': customer_mobile,
                'customer_mobile2': customer_mobile2,
                'customer_area_id': customer_area_id,
                'note': order_data.get('note', '') if order_data else '',
            })

            return {
                'success': True,
                'hold_order_id': hold_order.id,
                'message': 'Order placed on hold successfully',
            }

        except Exception as e:
            _logger.error(f"[HOLD ORDER] Error: {str(e)}")
            return {'success': False, 'error': str(e)}

    @api.model
    def restore_hold_order(self, hold_order_id, session_id):
        """Restore a held order back to the call center for editing and re-transfer"""
        try:
            session = self.browse(session_id)
            if not session or not session.config_id.is_call_center:
                return {'success': False, 'error': 'Invalid session'}

            order = self.env['pos.transferred.order'].browse(hold_order_id)
            if not order:
                return {'success': False, 'error': 'Hold order not found'}

            if order.state != 'hold':
                return {'success': False, 'error': 'Order is not in hold state'}

            if order.source_session_id.config_id.id != session.config_id.id:
                return {'success': False, 'error': 'You can only restore orders from your own call center'}

            order_data = json.loads(order.order_data) if order.order_data else {}

            order.write({'state': 'restored'})

            return {
                'success': True,
                'order_data': order_data,
                'customer_call_center_id': order.customer_call_center_id.id if order.customer_call_center_id else False,
            }

        except Exception as e:
            _logger.error(f"[RESTORE HOLD ORDER] Error: {str(e)}")
            return {'success': False, 'error': str(e)}



    def action_pos_session_close(self, *args, **kwargs):
        """Override to clean up transferred orders when call center session is closed"""
        # Clean up transferred orders for call center sessions before closing
        for session in self:
            if session.config_id.is_call_center:
                session._cleanup_transferred_orders()

        return super(PosSession, self).action_pos_session_close(*args, **kwargs)

    def _cleanup_transferred_orders(self):
        """Delete transferred orders from this call center session when closing

        This deletes all transferred orders (pending, received, paid, and cancelled)
        to clean up the track orders page for the next session.
        """
        if not self.config_id.is_call_center:
            return

        try:
            # Find all transferred orders from this call center session
            # Delete all states to fully clean up the track orders page
            transferred_orders = self.env['pos.transferred.order'].search([
                ('source_session_id.config_id', '=', self.config_id.id)
            ])

            if transferred_orders:
                count = len(transferred_orders)
                _logger.info(f"[SESSION CLOSE] Deleting {count} transferred orders from call center {self.config_id.name}")

                # Delete all transferred orders
                transferred_orders.unlink()
        except Exception as e:
            _logger.error(f"[SESSION CLOSE] Error cleaning up transferred orders: {str(e)}")
