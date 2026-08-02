# -*- coding: utf-8 -*-

import base64
import json
import urllib.request
import logging
import urllib.parse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from odoo import models, api, _, fields
from odoo.exceptions import UserError
from urllib.parse import urlparse, urlunparse


_logger = logging.getLogger(__name__)


class PosOrder(models.Model):
    _inherit = "pos.order"

    kitchen_last_print_snapshot = fields.Text(
        string="Kitchen Last Print Snapshot",
        help="JSON snapshot of the last successfully printed kitchen/prep state.",
        copy=False,
    )

    kitchen_initial_print_done = fields.Boolean(
        string="Kitchen Initial Print Done",
        help="Whether the initial kitchen/prep ticket has already been printed for this order.",
        default=False,
        copy=False,
    )

    kitchen_initial_print_snapshot = fields.Text(
        string="Kitchen Initial Print Snapshot",
        help="Immutable snapshot captured at the first successful kitchen/prep print.",
        copy=False,
    )

    def _is_call_center_order(self):
        self.ensure_one()
        return bool(getattr(self, "transferred_order_id", False))

    def _is_hall_order(self):
        self.ensure_one()
        if self._is_call_center_order():
            return False
        return bool(getattr(self, "table_id", False))

    def _gate_get_cairo_datetime(self):
        self.ensure_one()
        now_utc = datetime.now(timezone.utc)
        try:
            cairo_tz = ZoneInfo("Africa/Cairo")
            return now_utc.astimezone(cairo_tz)
        except Exception:
            return now_utc

    def _gate_get_cairo_datetime_str(self):
        self.ensure_one()
        dt = self._gate_get_cairo_datetime()
        return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else ""

    def _gate_get_captain_name(self):
        self.ensure_one()
        for field_name in ("employee_id", "waiter_id", "captain_id", "user_id"):
            value = getattr(self, field_name, False)
            if value:
                return value.name
        session_user = getattr(getattr(self, "session_id", False), "user_id", False)
        return session_user.name if session_user else ""

    def _gate_get_order_type_label(self):
        self.ensure_one()

        transferred = getattr(self, "transferred_order_id", False)
        table = getattr(self, "table_id", False)

        if transferred:
            delivery_type = getattr(transferred, "delivery_order_type", "") or ""
            if delivery_type == "delivery":
                return "Call Center => Delivery"
            return "Call Center => Pickup"

        if table:
            table_label = (
                getattr(table, "display_name", False)
                or getattr(table, "table_number", False)
                or getattr(table, "code", False)
                or "-"
            )
            label = f"Hall Table => {table_label}"
            captain = self._gate_get_captain_name()
            if captain:
                label += f" | Captain => {captain}"
            return label

        return "Takeaway Order"

    def _gate_get_general_order_notes(self):
        self.ensure_one()

        notes = []

        def _add_if_present(value):
            if not value:
                return
            clean = str(value).strip()
            if clean and clean not in notes:
                notes.append(clean)

        # Common order-level note fields on the order itself
        for field_name in (
                "note",
                "transfer_note",
                "general_note",
                "customer_note",
                "order_note",
                "pos_note",
                "kitchen_note",
                "internal_note",
        ):
            if hasattr(self, field_name):
                _add_if_present(getattr(self, field_name, False))

        # Common fields on linked transferred order if present
        transferred = getattr(self, "transferred_order_id", False)
        if transferred:
            for field_name in (
                    "note",
                    "transfer_note",
                    "general_note",
                    "customer_note",
                    "order_note",
                    "pos_note",
                    "kitchen_note",
                    "internal_note",
            ):
                if hasattr(transferred, field_name):
                    _add_if_present(getattr(transferred, field_name, False))

        return " | ".join(notes)

    def _gate_get_order_number(self):
        self.ensure_one()
        candidates = [
            str(getattr(self, "branch_tracking_number", "") or "").strip(),
            str(getattr(self, "daily_branch_tracking_number", "") or "").strip(),
            (self.pos_reference or "").strip(),
            (self.name or "").strip(),
            ((getattr(self, "transferred_order_id", False) and (self.transferred_order_id.name or "").strip()) or ""),
        ]
        for value in candidates:
            if value and value != "/":
                return value
        return ""

    def _gate_get_ticket_meta(self, printer):
        self.ensure_one()
        return {
            "order_type": self._gate_get_order_type_label(),
            "pos_name": self.config_id.name or "",
            "order_number": self._gate_get_order_number(),
            "general_note": self._gate_get_general_order_notes(),
            "printer_name": (printer.name or printer.cups_queue or "") if printer else "",
            "order_time": self._gate_get_cairo_datetime_str(),
        }

    @staticmethod
    def _gkp_normalize_note(line):
        return ((line.get("note") or "") or (line.get("customer_note") or "") or (line.get("description") or "") or "").strip()

    @classmethod
    def _gkp_normalize_lines(cls, raw_lines):
        if isinstance(raw_lines, dict):
            raw_lines = list(raw_lines.values())
        out = []
        for line in raw_lines or []:
            product_id = line.get("product_id")
            qty = line.get("qty", 0) or 0
            if not product_id:
                continue
            out.append({
                "product_id": product_id,
                "qty": qty,
                "note": cls._gkp_normalize_note(line),
                "name": line.get("name") or "",
            })
        return out

    @staticmethod
    def _gkp_build_sections(old_lines, new_lines, products):
        def group_by_pid(lines):
            out = {}
            for line in lines:
                pid = line["product_id"]
                out.setdefault(pid, []).append(line)
            return out

        def note_buckets(lines):
            buckets = {}
            for line in lines:
                note = (line.get("note") or "").strip()
                buckets[note] = buckets.get(note, 0) + (line.get("qty", 0) or 0)
            return buckets

        add_lines = []
        remove_lines = []
        edit_note_lines = []

        old_by_pid = group_by_pid(old_lines)
        new_by_pid = group_by_pid(new_lines)
        all_pids = set(old_by_pid.keys()) | set(new_by_pid.keys())

        for pid in all_pids:
            old_pid_lines = old_by_pid.get(pid, [])
            new_pid_lines = new_by_pid.get(pid, [])
            old_buckets = note_buckets(old_pid_lines)
            new_buckets = note_buckets(new_pid_lines)

            old_total = sum(old_buckets.values())
            new_total = sum(new_buckets.values())
            old_notes = [k for k, v in old_buckets.items() if v]
            new_notes = [k for k, v in new_buckets.items() if v]

            product = products.get(pid)
            product_name = product.display_name if product else str(pid)

            if (
                old_total == new_total
                and old_total
                and len(old_notes) == 1
                and len(new_notes) == 1
                and old_notes[0] != new_notes[0]
            ):
                edit_note_lines.append({
                    "product_id": pid,
                    "qty": new_total,
                    "name": product_name,
                    "note": new_notes[0],
                    "description": "Old Note: %s | New Note: %s" % (old_notes[0] or "-", new_notes[0] or "-"),
                })
                continue

            bucket_keys = set(old_buckets.keys()) | set(new_buckets.keys())
            for note in bucket_keys:
                qty_old = old_buckets.get(note, 0)
                qty_new = new_buckets.get(note, 0)
                diff = qty_new - qty_old
                if diff > 0:
                    add_lines.append({
                        "product_id": pid,
                        "qty": diff,
                        "name": product_name,
                        "note": note,
                        "description": "",
                    })
                elif diff < 0:
                    remove_lines.append({
                        "product_id": pid,
                        "qty": abs(diff),
                        "name": product_name,
                        "note": note,
                        "description": "",
                    })

        sections = []
        if add_lines:
            sections.append({"title": "ADD", "lines": add_lines})
        if remove_lines:
            sections.append({"title": "REMOVE", "lines": remove_lines})
        if edit_note_lines:
            sections.append({"title": "EDIT NOTES", "lines": edit_note_lines})
        return sections

    def _gate_export_current_snapshot(self):
        self.ensure_one()
        lines = []
        for line in self.lines:
            pid = line.product_id.id
            if not pid:
                continue
            note = ""
            for field in ("note", "customer_note"):
                if hasattr(line, field) and getattr(line, field):
                    note = getattr(line, field)
                    break
            lines.append({
                "product_id": pid,
                "qty": line.qty or 0,
                "note": (note or "").strip(),
            })

        return {
            "general_note": (self._gate_get_general_order_notes() or "").strip(),
            "lines": lines,
        }

    def _gate_get_stored_snapshot(self):
        self.ensure_one()

        def _normalize(raw):
            try:
                stored = json.loads(raw or "{}")
            except Exception:
                stored = {}

            if isinstance(stored, list):
                normalized = {"general_note": "", "lines": stored}
            elif isinstance(stored, dict):
                normalized = {
                    "general_note": (stored.get("general_note") or "").strip(),
                    "lines": stored.get("lines", []) or [],
                }
            else:
                normalized = {"general_note": "", "lines": []}
            return normalized

        if self._is_hall_order():
            marker = self._gate_get_hall_marker()
            if marker:
                for raw in (marker.latest_snapshot, marker.initial_snapshot):
                    normalized = _normalize(raw)
                    if normalized["lines"] or normalized["general_note"]:
                        return normalized

        for raw in (self.kitchen_last_print_snapshot, self.kitchen_initial_print_snapshot):
            normalized = _normalize(raw)
            if normalized["lines"] or normalized["general_note"]:
                return normalized

        return {"general_note": "", "lines": []}

    def _gate_get_snapshot_sections(self):
        self.ensure_one()

        old_snapshot = self._gate_get_stored_snapshot()
        old_lines = old_snapshot.get("lines", []) or []
        old_general_note = (old_snapshot.get("general_note", "") or "").strip()

        new_snapshot = self._gate_export_current_snapshot()
        new_lines = new_snapshot.get("lines", []) or []
        new_general_note = (new_snapshot.get("general_note", "") or "").strip()

        if not old_lines and old_general_note == "":
            return []

        product_ids = {line["product_id"] for line in (old_lines + new_lines) if line.get("product_id")}
        products = {p.id: p for p in self.env["product.product"].browse(list(product_ids)).exists()}

        sections = self._gkp_build_sections(old_lines, new_lines, products)

        if old_general_note != new_general_note:
            sections.append({
                "title": "EDIT GENERAL NOTES",
                "lines": [{
                    "product_id": False,
                    "qty": "",
                    "name": "General Order Notes",
                    "note": new_general_note,
                    "description": "Old Note: %s | New Note: %s" % (old_general_note or "-", new_general_note or "-"),
                }],
            })

        return sections

    def _gate_mark_snapshot_printed(self):
        self.ensure_one()
        current_json = json.dumps(self._gate_export_current_snapshot())

        vals = {
            "kitchen_last_print_snapshot": current_json,
            "kitchen_initial_print_done": True,
        }
        if not self.kitchen_initial_print_snapshot:
            vals["kitchen_initial_print_snapshot"] = current_json
        self.sudo().write(vals)

        if self._is_hall_order():
            marker = self._gate_get_or_create_hall_marker()
            marker_vals = {
                "latest_snapshot": current_json,
                "printed_at": fields.Datetime.now(),
            }
            if not marker.initial_snapshot:
                marker_vals["initial_snapshot"] = current_json
            if not marker.initial_print_done:
                marker_vals["initial_print_done"] = True
            marker.write(marker_vals)

    def _gate_has_initial_print_baseline(self):
        self.ensure_one()

        hall_marker = self._gate_get_hall_marker() if self._is_hall_order() else False

        return bool(
            (hall_marker and (
                        hall_marker.initial_print_done or hall_marker.initial_snapshot or hall_marker.latest_snapshot))
            or self.kitchen_initial_print_done
            or self.kitchen_last_print_snapshot
            or bool(getattr(self.transferred_order_id, "kitchen_prepaid_printed", False))
        )

    def _gate_has_pending_edit(self):
        self.ensure_one()
        transferred = getattr(self, "transferred_order_id", False)
        if transferred and getattr(transferred, "kitchen_edit_delta", False):
            return True
        return bool(self._gate_get_snapshot_sections())

    def _gate_order_has_lines_for_queue(self, cups_queue):
        self.ensure_one()
        return bool(self._gate_get_ticket_lines_for_queue(cups_queue))

    def _gate_get_section_lines_for_queue(self, sections, cups_queue):
        self.ensure_one()
        rules = self._gate_get_rules()
        prepared = []

        queue_is_involved = self._gate_order_has_lines_for_queue(cups_queue)

        for section in sections or []:
            title = (section.get("title") or "").strip()
            out_lines = []

            for line in section.get("lines", []) or []:
                product_id = line.get("product_id")

                if not product_id:
                    if not queue_is_involved:
                        continue
                    out_lines.append({
                        "qty": line.get("qty", ""),
                        "name": line.get("name", ""),
                        "note": line.get("note", ""),
                        "description": line.get("description", ""),
                    })
                    continue

                product = self.env["product.product"].browse(product_id).exists()
                if not product:
                    continue

                printers = self._gate_find_printers_for_product(product, rules)
                if not printers or not printers.filtered(lambda p: p.cups_queue == cups_queue):
                    continue

                out_lines.append({
                    "qty": line.get("qty", ""),
                    "name": line.get("name") or product.display_name,
                    "note": line.get("note", ""),
                    "description": line.get("description", ""),
                })

            if out_lines:
                prepared.append({
                    "title": title,
                    "lines": out_lines,
                })

        return prepared

    def _has_hall_preparation_marker(self):
        self.ensure_one()
        return bool(self._gate_get_hall_marker())

    def _create_hall_preparation_marker(self):
        self.ensure_one()
        return self._gate_get_or_create_hall_marker()

    def _should_skip_auto_kitchen_print(self):
        self.ensure_one()
        if self._gate_has_pending_edit():
            return False

        transferred = getattr(self, "transferred_order_id", False)
        if transferred and getattr(transferred, "kitchen_prepaid_printed", False):
            return True

        hall_marker = self._gate_get_hall_marker() if self._is_hall_order() else False
        if self._is_hall_order() and hall_marker and hall_marker.initial_print_done:
            return True

        return False

    @api.model
    def action_print_and_mark_kitchen_prepaid_by_transferred_order(self, transferred_order_id):
        if not transferred_order_id:
            return False
        order = self.search([("transferred_order_id", "=", transferred_order_id)], order="id desc", limit=1)
        if not order:
            _logger.warning(
                "DBG GKP action_print_and_mark_kitchen_prepaid_by_transferred_order NOT_FOUND transferred_order_id=%s",
                transferred_order_id,
            )
            return False
        transferred = order.transferred_order_id
        if transferred and transferred.kitchen_prepaid_printed and not order._gate_has_pending_edit():
            _logger.warning(
                "DBG GKP action_print_and_mark_kitchen_prepaid_by_transferred_order ALREADY_MARKED order=%s id=%s transferred_order_id=%s",
                order.name,
                order.id,
                transferred_order_id,
            )
            return True
        _logger.warning(
            "DBG GKP action_print_and_mark_kitchen_prepaid_by_transferred_order PRINT order=%s id=%s transferred_order_id=%s",
            order.name,
            order.id,
            transferred_order_id,
        )
        order._gate_print_kitchen_and_prep()
        if transferred and not transferred.kitchen_prepaid_printed:
            transferred.write({
                "kitchen_prepaid_printed": True,
                "kitchen_prepaid_printed_at": order.date_order or order.create_date,
            })
            _logger.warning(
                "DBG GKP action_print_and_mark_kitchen_prepaid_by_transferred_order MARKED order=%s id=%s transferred_order_id=%s",
                order.name,
                order.id,
                transferred_order_id,
            )
        return True

    @api.model
    def action_print_and_mark_hall_preparation_by_reference(self, pos_reference):
        if not pos_reference:
            return False
        order = self.search([("name", "=", pos_reference)], order="id desc", limit=1)
        if not order:
            _logger.warning(
                "DBG GKP action_print_and_mark_hall_preparation_by_reference NOT_FOUND pos_reference=%s",
                pos_reference,
            )
            return False
        if not order._is_hall_order():
            _logger.warning(
                "DBG GKP action_print_and_mark_hall_preparation_by_reference NOT_HALL order=%s id=%s",
                order.name,
                order.id,
            )
            return False
        if order._has_hall_preparation_marker() and not order._gate_has_pending_edit():
            _logger.warning(
                "DBG GKP action_print_and_mark_hall_preparation_by_reference ALREADY_MARKED order=%s id=%s",
                order.name,
                order.id,
            )
            return True
        _logger.warning(
            "DBG GKP action_print_and_mark_hall_preparation_by_reference PRINT order=%s id=%s",
            order.name,
            order.id,
        )
        order._gate_print_kitchen_and_prep()
        marker = order._create_hall_preparation_marker()
        _logger.warning(
            "DBG GKP HALL_BASELINE_ESTABLISHED order=%s id=%s pos_snapshot=%s marker_initial=%s marker_latest=%s",
            order.name,
            order.id,
            order.kitchen_last_print_snapshot,
            marker.initial_snapshot,
            marker.latest_snapshot,
        )
        _logger.warning(
            "DBG GKP action_print_and_mark_hall_preparation_by_reference MARKED order=%s id=%s",
            order.name,
            order.id,
        )
        return True

    def action_gate_print_kitchen_prep_tickets(self):
        for order in self:
            try:
                order._gate_print_kitchen_and_prep()
            except Exception:
                _logger.exception("GatePrint: manual kitchen/prep printing failed")
        return True

    @api.model
    def create_from_ui(self, orders, draft=False):
        res = super().create_from_ui(orders, draft=draft)

        try:
            self.env.flush_all()
            self.env.invalidate_all()

            order_model = self.env["pos.order"]
            touched_orders = order_model.browse()

            returned_ids = []
            for item in res or []:
                if isinstance(item, dict):
                    order_id = item.get("id") or item.get("pos_order_id")
                    if order_id:
                        returned_ids.append(order_id)
                elif isinstance(item, int):
                    returned_ids.append(item)

            if returned_ids:
                touched_orders |= order_model.browse(returned_ids).exists()

            refs = []
            for o in orders or []:
                if not isinstance(o, dict):
                    continue
                data = o.get("data", {}) or {}
                name = (data.get("name") or "").strip()
                pos_reference = (data.get("pos_reference") or "").strip()
                if name and name != "/":
                    refs.append(name)
                if pos_reference and pos_reference != "/":
                    refs.append(pos_reference)

            if refs:
                touched_orders |= order_model.search([
                    "|",
                    ("name", "in", refs),
                    ("pos_reference", "in", refs),
                ])

            touched_orders = touched_orders.exists()

            _logger.warning(
                "DBG GKP create_from_ui touched_orders=%s returned_ids=%s refs=%s",
                touched_orders.ids,
                returned_ids,
                refs,
            )

            for order in touched_orders:
                order = order_model.browse(order.id).exists()
                if not order:
                    continue

                hall_marker = order._gate_get_hall_marker() if order._is_hall_order() else False
                current_snapshot = order._gate_export_current_snapshot()
                stored_snapshot = order._gate_get_stored_snapshot()
                snapshot_sections = order._gate_get_snapshot_sections()
                already_printed = order._gate_has_initial_print_baseline()
                pending_edit = bool(snapshot_sections)
                current_general_note = order._gate_get_general_order_notes()

                _logger.warning(
                    "DBG GKP sync_from_ui CHECK order=%s id=%s already_printed=%s initial_done=%s hall_marker=%s marker_initial_done=%s state=%s current_general_note=%s stored_snapshot=%s current_snapshot=%s sections=%s",
                    order.name,
                    order.id,
                    already_printed,
                    order.kitchen_initial_print_done,
                    bool(hall_marker),
                    bool(hall_marker.initial_print_done) if hall_marker else False,
                    order.state,
                    current_general_note,
                    stored_snapshot,
                    current_snapshot,
                    snapshot_sections,
                )

                if not already_printed:
                    continue

                if order.state in ("cancel",):
                    continue

                if pending_edit:
                    _logger.warning("DBG GKP create_from_ui PRINT_EDIT order=%s id=%s", order.name, order.id)
                    order._gate_print_kitchen_and_prep()

        except Exception:
            _logger.exception("GatePrint: post-sync kitchen/prep edit printing failed (create_from_ui)")

        return res

    def action_pos_order_paid(self):
        res = super().action_pos_order_paid()
        try:
            for order in self:
                _logger.warning(
                    "DBG GKP action_pos_order_paid LOOP order=%s id=%s transferred=%s transferred_prepaid=%s hall_marker=%s table=%s pending_edit=%s",
                    order.name,
                    order.id,
                    bool(getattr(order, "transferred_order_id", False)),
                    bool(getattr(order.transferred_order_id, "kitchen_prepaid_printed", False)) if getattr(order, "transferred_order_id", False) else False,
                    bool(order._has_hall_preparation_marker()),
                    bool(getattr(order, "table_id", False)),
                    bool(order._gate_has_pending_edit()),
                )
                if order._should_skip_auto_kitchen_print():
                    _logger.warning("DBG GKP action_pos_order_paid SKIP duplicate order=%s id=%s", order.name, order.id)
                    continue
                order._gate_print_kitchen_and_prep()
        except Exception:
            _logger.exception("GatePrint: auto kitchen/prep printing failed (action_pos_order_paid)")
        return res

    def _gate_get_kitchen_printers(self):
        self.ensure_one()
        return self.env["gate.print.printer"].sudo().search([
            ("company_id", "=", self.company_id.id),
            ("active", "=", True),
            ("printer_type", "=", "kitchen"),
        ])

    def _gate_get_preparation_printers(self):
        self.ensure_one()
        config = getattr(self, "config_id", False)
        return (getattr(config, "gate_preparation_printer_ids", False) or self.env["gate.print.printer"]).sudo().filtered(
            lambda p: p.active and p.printer_type == "prep" and p.company_id.id == self.company_id.id
        )

    def _gate_get_all_ticket_lines(self):
        self.ensure_one()
        out = []
        for line in self.lines:
            product = line.product_id
            qty = getattr(line, "qty", False) or getattr(line, "qty_done", False) or 0
            out.append({
                "product_id": product.id if product else False,
                "qty": qty,
                "name": product.display_name if product else (getattr(line, "full_product_name", False) or getattr(line, "name", False) or ""),
                "note": ((getattr(line, "customer_note", False) or getattr(line, "note", False) or getattr(line, "full_product_name", False) or "") if not product else (getattr(line, "customer_note", False) or getattr(line, "note", False) or "")) or "",
            })
        return out

    def _gate_get_preparation_section_lines(self, sections):
        self.ensure_one()
        prepared = []
        for section in sections or []:
            title = (section.get("title") or "").strip()
            out_lines = []
            for line in section.get("lines", []) or []:
                out_lines.append({
                    "qty": line.get("qty", ""),
                    "name": line.get("name", ""),
                    "note": line.get("note", ""),
                    "description": line.get("description", ""),
                })
            if out_lines:
                prepared.append({
                    "title": title,
                    "lines": out_lines,
                })
        return prepared

    def _gate_print_kitchen_and_prep(self):
        self.ensure_one()

        transferred = getattr(self, "transferred_order_id", False)
        edit_payload = {}
        if transferred and getattr(transferred, "kitchen_edit_delta", False):
            try:
                edit_payload = json.loads(transferred.kitchen_edit_delta or "{}")
            except Exception:
                edit_payload = {}

        if not edit_payload.get("sections"):
            snapshot_sections = self._gate_get_snapshot_sections()
            if snapshot_sections:
                edit_payload = {"sections": snapshot_sections}

        if edit_payload.get("sections"):
            self._gate_print_kitchen_edit_ticket(edit_payload)
            if transferred:
                transferred.kitchen_edit_delta = False
            self._gate_mark_snapshot_printed()
            return

        kitchen_printers = self._gate_get_kitchen_printers()
        prep_printers = self._gate_get_preparation_printers()
        if not kitchen_printers and not prep_printers:
            _logger.warning("GatePrint: no active kitchen/prep printers configured")
            return

        printed_any = False

        for printer in kitchen_printers:
            lines = self._gate_get_ticket_lines_for_queue(printer.cups_queue)
            if not lines:
                continue
            order_no = self._gate_get_order_number()
            payload = {
                "printer": printer.cups_queue,
                "title": "KITCHEN / المطبخ",
                "order_name": f"Order #: {order_no}" if order_no else "",
                "datetime": self._gate_get_cairo_datetime_str(),
                "meta": self._gate_get_ticket_meta(printer),
                "lines": lines,
                "footer": self._gate_get_footer_text(),
            }
            if self.refunded_order_id:
                refund_order_no = self.refunded_order_id._gate_get_order_number()
                payload['order_name'] = f"Void of Order #: {refund_order_no}" if refund_order_no else ""
            self._gate_send_escpos_job(printer.cups_queue, payload)
            printed_any = True

        prep_lines = self._gate_get_all_ticket_lines()
        for printer in prep_printers:
            if not prep_lines:
                continue
            order_no = self._gate_get_order_number()
            payload = {
                "printer": printer.cups_queue,
                "title": "PREP / التحضير",
                "order_name": f"Order #: {order_no}" if order_no else "",
                "datetime": self._gate_get_cairo_datetime_str(),
                "meta": self._gate_get_ticket_meta(printer),
                "lines": prep_lines,
                "footer": self._gate_get_footer_text(),
            }
            self._gate_send_escpos_job(printer.cups_queue, payload)
            printed_any = True

        if printed_any:
            self._gate_mark_snapshot_printed()

    def _gate_print_kitchen_edit_ticket(self, edit_payload):
        self.ensure_one()
        sections = (edit_payload or {}).get("sections", []) or []
        if not sections:
            return

        for printer in self._gate_get_kitchen_printers():
            queue_sections = self._gate_get_section_lines_for_queue(sections, printer.cups_queue)
            if not queue_sections:
                continue
            order_no = self._gate_get_order_number()
            payload = {
                "printer": printer.cups_queue,
                "title": "EDIT ORDER",
                "order_name": f"Order #: {order_no}" if order_no else "",
                "datetime": self._gate_get_cairo_datetime_str(),
                "meta": self._gate_get_ticket_meta(printer),
                "sections": queue_sections,
                "footer": self._gate_get_footer_text(),
                "ticket_type": "edit",
            }
            self._gate_send_escpos_job(printer.cups_queue, payload)

        prep_sections = self._gate_get_preparation_section_lines(sections)
        if not prep_sections:
            return
        for printer in self._gate_get_preparation_printers():
            order_no = self._gate_get_order_number()
            payload = {
                "printer": printer.cups_queue,
                "title": "EDIT ORDER",
                "order_name": f"Order #: {order_no}" if order_no else "",
                "datetime": self._gate_get_cairo_datetime_str(),
                "meta": self._gate_get_ticket_meta(printer),
                "sections": prep_sections,
                "footer": self._gate_get_footer_text(),
                "ticket_type": "edit",
            }
            self._gate_send_escpos_job(printer.cups_queue, payload)

    def _gate_print_kitchen_cancel_ticket(self):
        self.ensure_one()

        for printer in self._gate_get_kitchen_printers():
            lines = self._gate_get_ticket_lines_for_queue(printer.cups_queue)
            if not lines:
                continue
            sections = [{
                "title": "CANCEL",
                "lines": [{
                    "qty": line.get("qty", ""),
                    "name": line.get("name", ""),
                    "note": line.get("note", ""),
                    "description": "",
                    "product_id": line.get("product_id", False),
                } for line in lines],
            }]
            order_no = self._gate_get_order_number()
            payload = {
                "printer": printer.cups_queue,
                "title": "CANCEL / إلغاء",
                "order_name": f"Order #: {order_no}" if order_no else "",
                "datetime": self._gate_get_cairo_datetime_str(),
                "meta": self._gate_get_ticket_meta(printer),
                "sections": sections,
                "footer": self._gate_get_footer_text(),
                "ticket_type": "cancel",
            }
            self._gate_send_escpos_job(printer.cups_queue, payload)

        prep_lines = self._gate_get_all_ticket_lines()
        if not prep_lines:
            return
        prep_sections = [{
            "title": "CANCEL",
            "lines": [{
                "qty": line.get("qty", ""),
                "name": line.get("name", ""),
                "note": line.get("note", ""),
                "description": "",
                "product_id": line.get("product_id", False),
            } for line in prep_lines],
        }]
        for printer in self._gate_get_preparation_printers():
            order_no = self._gate_get_order_number()
            payload = {
                "printer": printer.cups_queue,
                "title": "CANCEL / إلغاء",
                "order_name": f"Order #: {order_no}" if order_no else "",
                "datetime": self._gate_get_cairo_datetime_str(),
                "meta": self._gate_get_ticket_meta(printer),
                "sections": prep_sections,
                "footer": self._gate_get_footer_text(),
                "ticket_type": "cancel",
            }
            self._gate_send_escpos_job(printer.cups_queue, payload)

    def _gate_get_rules(self):
        return self.env["gate.print.rule"].sudo().search([
            ("company_id", "=", self.company_id.id),
            ("enabled", "=", True),
        ], order="sequence,id")

    def _gate_rule_matches_pos(self, rule):
        self.ensure_one()
        if not getattr(rule, "pos_config_ids", False):
            return True
        return bool(self.config_id and self.config_id in rule.pos_config_ids)

    def _gate_get_product_pos_categories(self, product):
        """
        Return only the product's direct POS categories.
        No parent category expansion.
        """
        categs = self.env["pos.category"]

        for candidate in (
            getattr(product, "pos_categ_id", False),
            getattr(product.product_tmpl_id, "pos_categ_id", False),
        ):
            if candidate:
                categs |= candidate

        if hasattr(product, "pos_categ_ids") and product.pos_categ_ids:
            categs |= product.pos_categ_ids

        if hasattr(product.product_tmpl_id, "pos_categ_ids") and product.product_tmpl_id.pos_categ_ids:
            categs |= product.product_tmpl_id.pos_categ_ids

        return categs

    def _gate_find_printers_for_product(self, product, rules):
        """
        Return ALL matching printers for this product.

        Matching is additive:
        - exact product rules
        - exact direct POS category rules

        Empty category rules are ignored to avoid catch-all behavior.
        No parent-category inheritance.
        """
        product_categories = self._gate_get_product_pos_categories(product)
        matched_printers = self.env["gate.print.printer"]

        scoped_rules = rules.filtered(lambda r: self._gate_rule_matches_pos(r))
        matched_rule_info = []

        for rule in scoped_rules:
            if rule.product_id and rule.product_id.id == product.id and rule.printer_id:
                matched_printers |= rule.printer_id
                matched_rule_info.append(
                    "[PRODUCT] rule=%s printer=%s queue=%s" % (
                        rule.name,
                        rule.printer_id.name or "",
                        rule.printer_id.cups_queue or "",
                    )
                )

        for rule in scoped_rules:
            if rule.product_id:
                continue

            rule_categs = self.env["pos.category"]
            if getattr(rule, "pos_categ_ids", False):
                rule_categs |= rule.pos_categ_ids
            if getattr(rule, "pos_categ_id", False):
                rule_categs |= rule.pos_categ_id

            if not rule_categs:
                continue

            if product_categories and (rule_categs & product_categories):
                if rule.printer_id:
                    matched_printers |= rule.printer_id
                    matched_rule_info.append(
                        "[CATEGORY] rule=%s printer=%s queue=%s rule_categs=%s" % (
                            rule.name,
                            rule.printer_id.name or "",
                            rule.printer_id.cups_queue or "",
                            rule_categs.mapped("name"),
                        )
                    )

        _logger.warning(
            "DBG GKP ROUTE product=%s product_id=%s direct_pos_categories=%s matched_printers=%s matched_rules=%s",
            product.display_name,
            product.id,
            product_categories.mapped("name"),
            matched_printers.mapped("cups_queue"),
            matched_rule_info,
        )

        return matched_printers

    def _gate_get_ticket_lines_for_queue(self, cups_queue):
        self.ensure_one()
        rules = self._gate_get_rules()
        out = []

        for line in self.lines:
            product = line.product_id
            printers = self._gate_find_printers_for_product(product, rules)

            _logger.warning(
                "DBG GKP LINE queue=%s product=%s product_id=%s matched_printers=%s",
                cups_queue,
                product.display_name,
                product.id,
                printers.mapped("cups_queue"),
            )

            if not printers or not printers.filtered(lambda p: p.cups_queue == cups_queue):
                continue

            note = ""
            for field in ("note", "customer_note"):
                if hasattr(line, field) and getattr(line, field):
                    note = getattr(line, field)
                    break

            out.append({
                "product_id": product.id,
                "qty": line.qty,
                "name": product.display_name,
                "note": note,
            })

        return out

    def _gate_send_pdf_to_print_server(self, cups_queue, pdf_bytes, filename):
        company = self.company_id
        url = (company.gate_print_url or "").strip()
        token = (company.gate_print_token or "").strip()
        if not url or not token:
            raise UserError(_("Gate Print URL / Token not configured on company"))

        att = self.env["ir.attachment"].sudo().create({
            "name": filename,
            "type": "binary",
            "datas": base64.b64encode(pdf_bytes),
            "mimetype": "application/pdf",
            "res_model": self._name,
            "res_id": self.id,
            "public": True,
        })
        if not att.access_token:
            att.sudo().generate_access_token()

        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url").rstrip("/")
        safe_name = urllib.parse.quote(filename)
        dbname = self.env.cr.dbname
        qs = urllib.parse.urlencode({
            "access_token": att.access_token,
            "download": 1,
            "db": dbname,
        })
        file_url = f"{base_url}/web/content/ir.attachment/{att.id}/datas/{safe_name}?{qs}"
        payload = {
            "printer": cups_queue,
            "file_url": file_url,
            "filename": filename,
            "odoo_db": self.env.cr.dbname,
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Print-Token": token},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                status = getattr(resp, "status", resp.getcode())
                body = resp.read().decode("utf-8", errors="replace")
                if status != 200:
                    raise UserError(_("Print server error (%s): %s") % (status, body))
        except UserError:
            raise
        except Exception as e:
            raise UserError(_("Print server unreachable: %s") % e)

    @staticmethod
    def _normalize_base(url: str) -> str:
        url = (url or "").strip().rstrip("/")
        if not url:
            return ""
        p = urlparse(url)
        return urlunparse((p.scheme, p.netloc, "", "", "", ""))

    def _gate_send_escpos_job(self, cups_queue, payload):
        company = self.company_id
        base = self._normalize_base(company.gate_print_url)
        token = (company.gate_print_token or "").strip()
        if not base or not token:
            raise UserError(_("Gate Print URL / Token not configured on company"))
        url = base + "/escpos"
        payload = dict(payload)
        payload["printer"] = cups_queue
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json", "X-Print-Token": token},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            if getattr(resp, "status", resp.getcode()) != 200:
                raise UserError(_("Print server error: %s") % body)

    def action_pos_order_cancel(self):
        for order in self:
            try:
                already_printed = order._gate_has_initial_print_baseline()
                if already_printed:
                    _logger.warning(
                        "DBG GKP action_pos_order_cancel PRINT_CANCEL order=%s id=%s",
                        order.name,
                        order.id,
                    )
                    order._gate_print_kitchen_cancel_ticket()
            except Exception:
                _logger.exception("GatePrint: cancel ticket printing failed before cancellation")

        return super().action_pos_order_cancel()

    @api.model
    def sync_from_ui(self, orders):
        res = super().sync_from_ui(orders)

        try:
            self.env.flush_all()
            self.env.invalidate_all()

            order_model = self.env["pos.order"]
            touched_orders = order_model.browse()

            refs = []
            uuids = []

            for o in orders or []:
                if not isinstance(o, dict):
                    continue

                name = (o.get("name") or "").strip()
                pos_reference = (o.get("pos_reference") or "").strip()
                uuid = (o.get("uuid") or "").strip()

                if name and name != "/":
                    refs.append(name)
                if pos_reference and pos_reference != "/":
                    refs.append(pos_reference)
                if uuid:
                    uuids.append(uuid)

            if refs:
                touched_orders |= order_model.search([
                    "|",
                    ("name", "in", refs),
                    ("pos_reference", "in", refs),
                ])

            if uuids and "uuid" in order_model._fields:
                touched_orders |= order_model.search([("uuid", "in", uuids)])

            touched_orders = touched_orders.exists()

            _logger.warning(
                "DBG GKP sync_from_ui touched_orders=%s refs=%s uuids=%s",
                touched_orders.ids,
                refs,
                uuids,
            )

            for order in touched_orders:
                order = order_model.browse(order.id).exists()
                if not order:
                    continue

                hall_marker = order._gate_get_hall_marker() if order._is_hall_order() else False
                current_snapshot = order._gate_export_current_snapshot()
                stored_snapshot = order._gate_get_stored_snapshot()
                snapshot_sections = order._gate_get_snapshot_sections()
                already_printed = order._gate_has_initial_print_baseline()
                pending_edit = bool(snapshot_sections)
                current_general_note = order._gate_get_general_order_notes()

                _logger.warning(
                    "DBG GKP sync_from_ui CHECK order=%s id=%s already_printed=%s initial_done=%s hall_marker=%s marker_initial_done=%s state=%s current_general_note=%s stored_snapshot=%s current_snapshot=%s sections=%s",
                    order.name,
                    order.id,
                    already_printed,
                    order.kitchen_initial_print_done,
                    bool(hall_marker),
                    bool(hall_marker.initial_print_done) if hall_marker else False,
                    order.state,
                    current_general_note,
                    stored_snapshot,
                    current_snapshot,
                    snapshot_sections,
                )

                if not already_printed:
                    continue

                if order.state in ("cancel",):
                    continue

                if pending_edit:
                    _logger.warning("DBG GKP sync_from_ui PRINT_EDIT order=%s id=%s", order.name, order.id)
                    order._gate_print_kitchen_and_prep()

        except Exception:
            _logger.exception("GatePrint: post-sync kitchen/prep edit printing failed (sync_from_ui)")

        return res

    def _gate_get_hall_marker(self):
        self.ensure_one()
        return self.env["gate.kitchen.print.marker"].sudo().search([
            ("pos_order_id", "=", self.id),
            ("marker_type", "=", "hall_preparation"),
        ], limit=1)

    def _gate_get_or_create_hall_marker(self):
        self.ensure_one()
        marker = self._gate_get_hall_marker()
        if not marker:
            marker = self.env["gate.kitchen.print.marker"].sudo().create({
                "pos_order_id": self.id,
                "marker_type": "hall_preparation",
            })
        return marker

    def _gate_get_footer_text(self):
        self.ensure_one()
        tmp = "........ Powered by Signature ........\r\n"
        tmp += "---------------------------------------\r\n"
        tmp += "---------------------------------------\r\n"
        tmp += "--------------------------------------\r\n"
        tmp += "........ Powered by Signature ........\r\n"

        return (tmp)