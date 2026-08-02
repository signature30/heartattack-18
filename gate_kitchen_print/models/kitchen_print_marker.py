# -*- coding: utf-8 -*-

from odoo import models, fields


class GateKitchenPrintMarker(models.Model):
    _name = "gate.kitchen.print.marker"
    _description = "Gate Kitchen Print Marker"
    _order = "id desc"

    pos_order_id = fields.Many2one(
        "pos.order",
        string="POS Order",
        required=True,
        ondelete="cascade",
        index=True,
    )
    marker_type = fields.Selection(
        [
            ("hall_preparation", "Hall Preparation"),
        ],
        string="Marker Type",
        required=True,
        index=True,
    )
    printed_at = fields.Datetime(
        string="Printed At",
        required=True,
        default=fields.Datetime.now,
    )

    initial_snapshot = fields.Text()
    latest_snapshot = fields.Text()
    initial_print_done = fields.Boolean(default=False)