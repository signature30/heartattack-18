# -*- coding: utf-8 -*-

import base64
import json
import urllib.request
import logging
import urllib.parse

from odoo import models, api, _
from odoo.exceptions import UserError
from urllib.parse import urlparse, urlunparse

_logger = logging.getLogger(__name__)


class PosOrder(models.Model):
    _inherit = "pos.order"

    # ------------------------------------------------------------
    # PUBLIC BUTTON (used by backend form)
    # ------------------------------------------------------------
    def action_gate_print_kitchen_prep_tickets(self):
        """
        Manual button to print kitchen/prep tickets.
        Used for testing and reprints.
        """
        for order in self:
            try:
                order._gate_print_kitchen_and_prep()
            except Exception:
                _logger.exception("GatePrint: manual kitchen/prep printing failed")
        return True

    # ------------------------------------------------------------
    # POS AUTO PRINT HOOK (Odoo 18 CE)
    # ------------------------------------------------------------
    @api.model
    def create_from_ui(self, orders, draft=False):
        res = super().create_from_ui(orders, draft=draft)

        if not draft:
            try:
                order_ids = []

                # Odoo may return: [1,2] OR [{"id":1}, {"id":2}] OR {"ids":[...]} OR {"id":...}
                if isinstance(res, list):
                    for x in res:
                        if isinstance(x, int):
                            order_ids.append(x)
                        elif isinstance(x, dict) and x.get("id"):
                            order_ids.append(x["id"])

                elif isinstance(res, dict):
                    for key in ("ids", "order_ids", "pos_order_ids"):
                        if res.get(key):
                            # can be [1,2] or [{"id":1}, ...]
                            for x in res[key]:
                                if isinstance(x, int):
                                    order_ids.append(x)
                                elif isinstance(x, dict) and x.get("id"):
                                    order_ids.append(x["id"])
                            break
                    if not order_ids and res.get("id"):
                        order_ids = [res["id"]]

                order_ids = [i for i in order_ids if isinstance(i, int)]

                for order in self.browse(order_ids).exists():
                    order._gate_print_kitchen_and_prep()

            except Exception:
                _logger.exception("GatePrint: auto kitchen/prep printing failed (create_from_ui)")

        return res

    def action_pos_order_paid(self):
        res = super().action_pos_order_paid()
        try:
            for order in self:
                order._gate_print_kitchen_and_prep()
        except Exception:
            _logger.exception("GatePrint: auto kitchen/prep printing failed (action_pos_order_paid)")
        return res

    # ------------------------------------------------------------
    # CORE PRINT FLOW
    # ------------------------------------------------------------
    def _gate_print_kitchen_and_prep(self):
        from datetime import datetime
        
        self.ensure_one()

        printers = self.env["gate.print.printer"].sudo().search([
            ("company_id", "=", self.company_id.id),
            ("active", "=", True),
            ("printer_type", "in", ["kitchen", "prep"]),
        ])

        if not printers:
            _logger.warning("GatePrint: no active kitchen/prep printers configured")
            return

        for printer in printers:
            lines = self._gate_get_ticket_lines_for_queue(printer.cups_queue)
            if not lines:
                continue

            payload = {
                "printer": printer.cups_queue,
                "title": "KITCHEN / المطبخ" if printer.printer_type == "kitchen" else "PREP / التحضير",
                "order_name": self.name or "",
                "datetime": (self.date_order.strftime("%Y-%m-%d %H:%M:%S") if self.date_order else ""),
                "lines": lines,
                "footer": "",  # optional
            }

            self._gate_send_escpos_job(printer.cups_queue, payload)




    # ------------------------------------------------------------
    # ROUTING LOGIC
    # ------------------------------------------------------------
    def _gate_get_rules(self):
        return self.env["gate.print.rule"].sudo().search([
            ("company_id", "=", self.company_id.id),
            ("enabled", "=", True),
        ], order="sequence,id")

    def _gate_find_printer_for_product(self, product, rules):
        # 1) Product override
        for rule in rules:
            if rule.product_id and rule.product_id.id == product.id:
                return rule.printer_id

        # 2) POS category (Odoo 18 safe lookup)
        categ = (
            getattr(product, "pos_categ_id", False)
            or getattr(product.product_tmpl_id, "pos_categ_id", False)
        )

        if not categ and hasattr(product, "pos_categ_ids") and product.pos_categ_ids:
            categ = product.pos_categ_ids[0]
        if not categ and hasattr(product.product_tmpl_id, "pos_categ_ids") and product.product_tmpl_id.pos_categ_ids:
            categ = product.product_tmpl_id.pos_categ_ids[0]

        while categ:
            for rule in rules:
                if rule.pos_categ_id and rule.pos_categ_id.id == categ.id:
                    return rule.printer_id
            categ = categ.parent_id

        return None

    def _gate_get_ticket_lines_for_queue(self, cups_queue):
        self.ensure_one()
        rules = self._gate_get_rules()

        out = []
        for line in self.lines:
            product = line.product_id
            printer = self._gate_find_printer_for_product(product, rules)
            if not printer:
                continue
            if printer.cups_queue != cups_queue:
                continue

            note = ""
            for field in ("note", "customer_note"):
                if hasattr(line, field) and getattr(line, field):
                    note = getattr(line, field)
                    break

            out.append({
                "qty": line.qty,
                "name": product.display_name,
                "note": note,
            })

        return out

    # ------------------------------------------------------------
    # PRINT SERVER CALL
    # ------------------------------------------------------------
    def _gate_send_pdf_to_print_server(self, cups_queue, pdf_bytes, filename):
        company = self.company_id

        url = (company.gate_print_url or "").strip()          # e.g. http://192.168.1.4 OR https://print.domain
        token = (company.gate_print_token or "").strip()

        if not url or not token:
            raise UserError(_("Gate Print URL / Token not configured on company"))

        # 1) store pdf as attachment on the POS order
        att = self.env["ir.attachment"].sudo().create({
            "name": filename,
            "type": "binary",
            "datas": base64.b64encode(pdf_bytes),
            "mimetype": "application/pdf",
            "res_model": self._name,
            "res_id": self.id,

            # IMPORTANT: allow unauthenticated download via /web/content
            "public": True,
        })
        
        # 2) build file_url that the print server can fetch

        # Ensure attachment has a public access token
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
        
        #self.env.cr.commit() # To Be Removed

        payload = {
            "printer": cups_queue,
            "file_url": file_url,
            "filename": filename,
            "odoo_db": self.env.cr.dbname,
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "X-Print-Token": token,
            },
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

# -----------------------------------------
#              Send JSON
# -----------------------------------------

    @staticmethod
    def _normalize_base(url: str) -> str:
        url = (url or "").strip().rstrip("/")
        if not url:
            return ""
        p = urlparse(url)
        # keep scheme+netloc only (drop any path like /print)
        return urlunparse((p.scheme, p.netloc, "", "", "", ""))


    def _gate_send_escpos_job(self, cups_queue, payload):
        company = self.company_id
        base = self._normalize_base(company.gate_print_url)
        token = (company.gate_print_token or "").strip()
        if not base or not token:
            raise UserError(_("Gate Print URL / Token not configured on company"))

        url = base + "/escpos"
        payload = dict(payload)
        payload["printer"] = cups_queue  # IMPORTANT: your Flask expects printer inside payload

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
