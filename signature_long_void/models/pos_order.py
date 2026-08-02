from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)


class PosOrder(models.Model):
    _inherit = 'pos.order'

    void_type = fields.Selection(
        [('short', 'Short Void'), ('long', 'Long Void')],
        string='Void Type',
        help='Type of void selected for this refund order.',
        copy=False
    )

    long_void_picking_id = fields.Many2one(
        'stock.picking',
        string='Long Void Scrap Picking',
        help='The scrap picking created for this long void refund.',
        copy=False
    )

    @api.model
    def _order_fields(self, ui_order):
        """Add void_type to the order fields that can be set from UI"""
        order_fields = super()._order_fields(ui_order)
        order_fields['void_type'] = ui_order.get('void_type', False)
        _logger.info("POS Order - void_type from UI: %s", ui_order.get('void_type'))
        return order_fields

    def _is_refund_order(self):
        """Check if this order is a refund (has negative quantity lines)"""
        self.ensure_one()
        return any(line.qty < 0 for line in self.lines)

    def _prepare_long_void_picking_values(self):
        """Prepare values for creating a scrap picking for long void"""
        self.ensure_one()

        if not self.config_id.long_void_operation_type_id:
            return False

        picking_type = self.config_id.long_void_operation_type_id
        location_id = picking_type.default_location_src_id.id
        location_dest_id = picking_type.default_location_dest_id.id or self.env.ref('stock.stock_location_scrapped').id

        return {
            'picking_type_id': picking_type.id,
            'location_id': location_id,
            'location_dest_id': location_dest_id,
            'origin': self.name,
            'pos_session_id': self.session_id.id,
            'pos_order_id': self.id,
            'move_type': 'direct',
            'company_id': self.company_id.id,
        }

    def _prepare_long_void_move_values(self, picking, line):
        """Prepare values for creating a stock move for a refunded line"""
        self.ensure_one()

        picking_type = self.config_id.long_void_operation_type_id
        location_id = picking_type.default_location_src_id.id
        location_dest_id = picking_type.default_location_dest_id.id or self.env.ref('stock.stock_location_scrapped').id

        return {
            'name': _('Scrap: %s', line.product_id.display_name),
            'product_id': line.product_id.id,
            'product_uom_qty': abs(line.qty),
            'product_uom': line.product_id.uom_id.id,
            'picking_id': picking.id,
            'location_id': location_id,
            'location_dest_id': location_dest_id,
            'company_id': self.company_id.id,
            'origin': self.name,
        }

    def _create_long_void_scrap_picking(self):
        """Create a scrap picking for long void refund"""
        self.ensure_one()

        # Only create if operation type is configured and this is a refund
        if not self.config_id.long_void_operation_type_id or not self._is_refund_order():
            return False

        # Don't create if already exists (check field)
        if self.long_void_picking_id:
            _logger.info("Long Void: Scrap picking already exists for order %s: %s",
                        self.name, self.long_void_picking_id.name)
            return self.long_void_picking_id

        # Fix any pickings with temporary origin "/" (from before the fix)
        temp_pickings = self.env['stock.picking'].search([
            ('origin', '=', '/'),
            ('picking_type_id', '=', self.config_id.long_void_operation_type_id.id),
            ('pos_order_id', '=', self.id),
        ])
        if temp_pickings:
            _logger.warning("Long Void: Updating %d temporary scrap picking(s) origin from '/' to '%s'",
                           len(temp_pickings), self.name)
            # Update their origin to the proper order name
            temp_pickings.write({'origin': self.name})
            # Use the first one as the official scrap picking
            self.long_void_picking_id = temp_pickings[0].id
            _logger.info("Long Void: Reusing updated picking %s for order %s",
                        temp_pickings[0].name, self.name)
            return temp_pickings[0]

        # Also check if a picking already exists with this origin (safety check)
        existing_picking = self.env['stock.picking'].search([
            ('origin', '=', self.name),
            ('picking_type_id', '=', self.config_id.long_void_operation_type_id.id),
            ('pos_order_id', '=', self.id),
        ], limit=1)

        if existing_picking:
            _logger.warning("Long Void: Found existing scrap picking %s for order %s, reusing it",
                           existing_picking.name, self.name)
            self.long_void_picking_id = existing_picking.id
            return existing_picking

        # Prepare picking values
        picking_vals = self._prepare_long_void_picking_values()
        if not picking_vals:
            return False

        _logger.info("Long Void: Creating new scrap picking for order %s", self.name)
        picking = self.env['stock.picking'].create(picking_vals)

        # Create stock moves for each refunded line (negative qty lines)
        for line in self.lines.filtered(lambda l: l.qty < 0 and l.product_id.type in ['product', 'consu']):
            move_vals = self._prepare_long_void_move_values(picking, line)
            self.env['stock.move'].create(move_vals)

        # Confirm the picking if it has moves
        if picking.move_ids:
            picking.action_confirm()
            picking.action_assign()

        self.long_void_picking_id = picking.id
        return picking

    def _process_saved_order(self, draft):
        """Override to handle long void scrap picking creation after normal refund picking"""
        # Use context flag to prevent duplicate creation in same transaction
        import traceback

        # First, call parent to create the order and normal refund picking
        order_id = super()._process_saved_order(draft)

        # Convert to recordset if needed
        order = self.browse(order_id) if isinstance(order_id, int) else order_id

        # Check if we're already processing long void for this order (prevent recursion/duplicates)
        context_key = f'long_void_processing_{order.id}'
        if self.env.context.get(context_key):
            _logger.info("Long Void: Already processing order %s in this context, skipping", order.name)
            return order_id

        _logger.info("Long Void: Processing order %s, void_type=%s, is_refund=%s, has_scrap_picking=%s",
                     order.name, order.void_type, order._is_refund_order(), bool(order.long_void_picking_id))

        # Skip if order name is still temporary (/) - wait for proper sequence number
        if order.name == '/':
            _logger.info("Long Void: Order name is still temporary (/), skipping scrap picking creation")
            return order_id

        # Log the call stack to understand where we're being called from
        _logger.debug("Long Void: Call stack:\n%s", ''.join(traceback.format_stack()[-5:]))

        # Check if we should create a scrap picking (only for LONG VOID refunds)
        # Also check that we haven't already created one
        if (order.config_id.long_void and
            order.config_id.long_void_operation_type_id and
            order._is_refund_order() and
            order.void_type == 'long' and
            not order.long_void_picking_id):  # Don't create if already exists

            # Set context flag to prevent duplicate creation
            _logger.info("Long Void: Attempting to create scrap picking for order %s", order.name)
            scrap_picking = order.with_context(**{context_key: True})._create_long_void_scrap_picking()

            if scrap_picking:
                _logger.info("Long Void: Scrap picking created: %s", scrap_picking.name)

                # Validate immediately if real-time inventory management
                # Check session's update_stock_at_closing field
                if not order.session_id.update_stock_at_closing:
                    if scrap_picking.state == 'assigned':
                        try:
                            scrap_picking.button_validate()
                            _logger.info("Long Void: Scrap picking validated: %s", scrap_picking.name)
                        except (UserError, Exception) as e:
                            # Log error but don't block the order
                            _logger.error("Long Void: Error validating scrap picking: %s", str(e))
            else:
                _logger.warning("Long Void: Failed to create scrap picking for order %s", order.name)
        else:
            if order.long_void_picking_id:
                _logger.info("Long Void: Scrap picking already exists for order %s: %s",
                           order.name, order.long_void_picking_id.name)

        return order_id


class PosSession(models.Model):
    _inherit = 'pos.session'

    def _validate_session(self, balancing_account=False, amount_to_balance=0, bank_payment_method_diffs=None):
        """Override to process long void pickings at session closing"""
        res = super()._validate_session(balancing_account, amount_to_balance, bank_payment_method_diffs)

        # Process scrap pickings that are pending when session closes
        scrap_pickings = self.order_ids.mapped('long_void_picking_id').filtered(
            lambda p: p.state == 'assigned'
        )

        for picking in scrap_pickings:
            try:
                picking.button_validate()
            except (UserError, Exception):
                # Continue with other pickings if one fails
                pass

        return res
