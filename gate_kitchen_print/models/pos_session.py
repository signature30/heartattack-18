from odoo import models, api
import json


class PosSession(models.Model):
    _inherit = "pos.session"

    @api.model
    def transfer_order_to_session(
        self,
        session_id,
        order_data,
        customer_data,
        current_session,
        old_transferred_order_id=None,
    ):
        result = super().transfer_order_to_session(
            session_id,
            order_data,
            customer_data,
            current_session,
            old_transferred_order_id,
        )
        if (
            not result
            or not result.get("success")
            or not result.get("transferred_order_id")
            or not old_transferred_order_id
        ):
            return result

        new_transfer = self.env["pos.transferred.order"].browse(result["transferred_order_id"])
        old_transfer = self.env["pos.transferred.order"].browse(old_transferred_order_id)
        if not new_transfer or not old_transfer:
            return result

        try:
            old_data = json.loads(old_transfer.order_data or "{}")
            new_data = json.loads(new_transfer.order_data or "{}")
        except Exception:
            return result

        pos_order_model = self.env["pos.order"]
        old_lines = pos_order_model._gkp_normalize_lines(old_data.get("lines", []))
        new_lines = pos_order_model._gkp_normalize_lines(new_data.get("lines", []))

        product_ids = {line["product_id"] for line in old_lines + new_lines if line.get("product_id")}
        products = {p.id: p for p in self.env["product.product"].browse(list(product_ids)).exists()}

        sections = pos_order_model._gkp_build_sections(old_lines, new_lines, products)
        if sections:
            try:
                new_transfer.kitchen_edit_delta = json.dumps({"sections": sections})
            except Exception:
                new_transfer.kitchen_edit_delta = False

        return result

    @api.model
    def cancel_transferred_order(self, transferred_order_id, session_id, cancel_reason=None):
        result = super().cancel_transferred_order(transferred_order_id, session_id,cancel_reason)
        if not result or not result.get("success"):
            return result
        transferred = self.env["pos.transferred.order"].browse(transferred_order_id)
        if not transferred:
            return result
        pos_orders = self.env["pos.order"].search([("transferred_order_id", "=", transferred.id)])
        for pos_order in pos_orders:
            if pos_order.state == "cancel":
                pos_order._gate_print_kitchen_cancel_ticket()
        return result
