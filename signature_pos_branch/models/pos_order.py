# -*- coding: utf-8 -*-
from odoo import models, fields, api
import logging

_logger = logging.getLogger(__name__)

class PosOrder(models.Model):
    _inherit = 'pos.order'

    branch_id = fields.Many2one(
        'pos.branch',
        string='Branch',
        store=True,
        readonly=True,
        help='Branch from POS Configuration',
        index=True,
        ondelete='restrict'  # Prevent branch deletion if it has orders
    )
    branch_tracking_number = fields.Integer(
        string='Branch Tracking Number',
        help='Tracking number from branch sequence. 0 indicates a voided/refund order.',
        copy=False,
        readonly=True
    )
    daily_branch_tracking_number = fields.Integer(
        string='Daily Branch Tracking Number',
        help='Daily tracking number from branch (resets at day_start). 0 indicates a voided/refund order.',
        copy=False,
        readonly=True
    )

    def _prepare_refund_values(self, current_session):
        """Override to ensure refund/void orders always get sequence 0."""
        values = super()._prepare_refund_values(current_session)
        # Voided/refund orders must never consume a sequence number.
        # Setting to 0 explicitly here covers the backend-void path
        # (order.copy(refund_vals)). The frontend path is handled in
        # _complete_values_from_session by detecting refund lines.
        values['branch_tracking_number'] = 0
        values['daily_branch_tracking_number'] = 0
        return values

    @api.model
    def _complete_values_from_session(self, session, values):
        """Add branch_id and branch_tracking_number from session config.

        Voided/refund orders (detected by lines that reference a refunded
        order line) always receive sequence 0 so they can be easily
        segregated from active orders in backend views.
        """
        values = super()._complete_values_from_session(session, values)

        config = session.config_id
        if not config.branch_id:
            return values

        # Always set branch_id from current session config
        if not values.get('branch_id'):
            values['branch_id'] = config.branch_id.id

        # Only assign sequence numbers for orders that actually have lines.
        # Empty placeholder orders (created by add_new_order() as a blank canvas)
        # must not consume sequence numbers — they would create gaps every time a
        # transferred order is received, because the auto-receive service always
        # calls add_new_order() a second time after processing the transferred order.
        if not values.get('lines'):
            return values

        # Detect refund/void orders by checking whether any order line carries
        # a reference back to the line it refunds.  This covers both:
        #   • frontend refunds (sent via sync_from_ui with refunded_orderline_id)
        #   • backend-void orders (already handled by _prepare_refund_values,
        #     but the guard here is kept for safety)
        lines = values.get('lines') or []
        is_refund = any(
            isinstance(line, (list, tuple))
            and len(line) >= 3
            and isinstance(line[2], dict)
            and line[2].get('refunded_orderline_id')
            for line in lines
        )

        if is_refund:
            # Voided/refund orders always get sequence 0
            values['branch_tracking_number'] = 0
            values['daily_branch_tracking_number'] = 0
            _logger.debug(
                'POS branch: refund/void order detected — sequence set to 0'
            )
            return values

        branch = config.branch_id

        # Assign tracking number if not already provided
        if not values.get('branch_tracking_number'):
            if branch.start_sequence and branch.end_sequence:
                values['branch_tracking_number'] = branch.get_next_tracking_number()

        # Assign daily tracking number if not already provided
        if not values.get('daily_branch_tracking_number'):
            values['daily_branch_tracking_number'] = branch.get_next_daily_tracking_number()

        return values
