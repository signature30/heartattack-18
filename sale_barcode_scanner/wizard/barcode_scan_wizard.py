import base64
import csv
import io

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class BarcodeScanWizard(models.TransientModel):
    _name = 'sale.barcode.scan.wizard'
    _description = 'Barcode Scan Wizard'

    sale_order_id = fields.Many2one('sale.order', required=True, ondelete='cascade')
    scan_field = fields.Text(string="Scan Serial / Barcode")
    line_ids = fields.One2many('sale.barcode.scan.line', 'wizard_id', string="Scanned Lines")

    lot_ids = fields.Many2many('stock.lot', string='Serial Numbers')
    available_lot_ids = fields.Many2many('stock.lot', compute='_compute_available_lot_ids')

    import_file = fields.Binary(string='Import File', attachment=False)
    import_filename = fields.Char(string='Filename')
    import_summary = fields.Text(string='Import Result', readonly=True)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _warehouse_locations(self):
        warehouse = self.sale_order_id.warehouse_id
        if not warehouse or not warehouse.lot_stock_id:
            return self.env['stock.location']
        return self.env['stock.location'].search([
            ('id', 'child_of', warehouse.lot_stock_id.id),
        ])

    @api.depends('sale_order_id')
    def _compute_available_lot_ids(self):
        for rec in self:
            locations = rec._warehouse_locations()
            if not locations:
                rec.available_lot_ids = False
                continue
            quants = self.env['stock.quant'].search([
                ('location_id', 'in', locations.ids),
                ('quantity', '>', 0),
                ('lot_id', '!=', False),
            ])
            rec.available_lot_ids = quants.mapped('lot_id')

    def _lines_from_lots(self, lots):
        """Build create-vals list from a lot recordset, skipping duplicates/in-progress."""
        existing = {l.lot_id.id for l in self.line_ids if l.lot_id}
        in_progress_lots = self.env['stock.move.line'].search([
            ('lot_id', 'in', lots.ids),
            ('state', 'not in', ('done', 'cancel')),
        ]).mapped('lot_id')

        vals, skipped_dup, skipped_progress = [], [], []
        for lot in lots:
            if lot.id in existing:
                skipped_dup.append(lot.name)
            elif lot in in_progress_lots:
                skipped_progress.append(lot.name)
            else:
                vals.append({
                    'wizard_id': self.id,
                    'serial_number': lot.name,
                    'product_id': lot.product_id.id,
                    'lot_id': lot.id,
                    'qty': 1.0,
                })
                existing.add(lot.id)
        return vals, skipped_dup, skipped_progress

    def _reopen(self):
        return {
            'name': _('Barcode Scanner'),
            'type': 'ir.actions.act_window',
            'res_model': self._name,
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    # ── Camera scan (single serial via onchange) ──────────────────────────────

    @api.onchange('scan_field')
    def _onchange_scan_field(self):
        if not self.scan_field:
            return
        serial = self.scan_field.strip()
        self.scan_field = ''
        if not serial:
            return

        warehouse = self.sale_order_id.warehouse_id
        locations = self.env['stock.location'].search([
            ('id', 'child_of', warehouse.lot_stock_id.id),
        ]) if warehouse and warehouse.lot_stock_id else None

        lot = self.env['stock.lot'].search([('name', '=', serial)], limit=1)

        if locations is not None:
            has_stock = bool(lot) and bool(self.env['stock.quant'].search([
                ('lot_id', '=', lot.id),
                ('location_id', 'in', locations.ids),
                ('quantity', '>', 0),
            ], limit=1))
            if not has_stock:
                return {'warning': {
                    'title': _('Not Found'),
                    'message': _('Not found in warehouse %s') % warehouse.name,
                }}
        elif not lot or not lot.product_qty:
            return {'warning': {'title': _('Not Found'), 'message': _('Serial number not found: %s') % serial}}

        if self.env['stock.move.line'].search([
            ('lot_id', '=', lot.id),
            ('state', 'not in', ('done', 'cancel')),
        ], limit=1):
            return {'warning': {'title': _('Not Found'), 'message': _('Serial number not found: %s') % serial}}
        if lot.product_id.tracking != 'serial':
            return {'warning': {'title': _('Invalid Product'), 'message': _("'%s' is not tracked by Serial Number") % lot.product_id.name_get()[0][1]}}
        if self.line_ids.filtered(lambda l: l.serial_number == serial):
            return {'warning': {'title': _('Already Scanned'), 'message': _("'%s' has already been scanned.") % serial}}

        wizard_id = self._origin.id
        if isinstance(wizard_id, int):
            new_line = self.env['sale.barcode.scan.line'].create({
                'wizard_id': wizard_id,
                'serial_number': serial,
                'product_id': lot.product_id.id,
                'lot_id': lot.id,
                'qty': 1.0,
            })
            self.line_ids = self.line_ids | new_line
        else:
            self.line_ids = [(0, 0, {
                'serial_number': serial,
                'product_id': lot.product_id.id,
                'lot_id': lot.id,
                'qty': 1.0,
            })]

    # ── Manual lot selection ───────────────────────────────────────────────────

    def action_add_lots(self):
        self.ensure_one()
        if not self.lot_ids:
            raise UserError(_("Please select at least one serial number."))

        vals, skipped_dup, skipped_progress = self._lines_from_lots(self.lot_ids)

        if not vals:
            raise UserError(_("All selected serial numbers are already scanned or in a pending transfer."))

        self.env['sale.barcode.scan.line'].create(vals)
        self.lot_ids = [(5,)]
        return self._reopen()

    # ── File import ───────────────────────────────────────────────────────────

    def _parse_import_file(self):
        file_data = base64.b64decode(self.import_file)
        filename = (self.import_filename or '').lower()
        serials = []

        if filename.endswith(('.xlsx', '.xls')):
            try:
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(file_data), read_only=True, data_only=True)
                ws = wb.active
                for row in ws.iter_rows(min_row=1, values_only=True):
                    val = row[0] if row else None
                    if val is not None:
                        if isinstance(val, float) and val.is_integer():
                            serial = str(int(val)).strip()
                        else:
                            serial = str(val).strip()
                        if serial:
                            serials.append(serial)
                wb.close()
            except Exception as e:
                raise UserError(_("Could not read Excel file: %s") % e)
        else:
            try:
                content = file_data.decode('utf-8-sig', errors='replace')
                for row in csv.reader(io.StringIO(content)):
                    if row and row[0].strip():
                        serials.append(row[0].strip())
            except Exception as e:
                raise UserError(_("Could not read file: %s") % e)

        return serials

    def action_import_serials(self):
        self.ensure_one()
        if not self.import_file:
            raise UserError(_("Please upload a file first."))

        raw_serials = self._parse_import_file()
        if not raw_serials:
            raise UserError(_("No serial numbers found in the uploaded file."))

        # Deduplicate while preserving order; track file-level duplicates
        seen, unique_serials, file_dups = set(), [], []
        for s in raw_serials:
            if s in seen:
                file_dups.append(s)
            else:
                seen.add(s)
                unique_serials.append(s)

        # Resolve which serials exist in the warehouse
        locations = self._warehouse_locations()
        if locations:
            quants = self.env['stock.quant'].search([
                ('location_id', 'in', locations.ids),
                ('quantity', '>', 0),
                ('lot_id', '!=', False),
            ])
            warehouse_lot_map = {lot.name: lot for lot in quants.mapped('lot_id')}
        else:
            warehouse_lot_map = {}

        existing_serials = {l.serial_number for l in self.line_ids}
        in_progress_lot_names = set(
            self.env['stock.move.line'].search([
                ('state', 'not in', ('done', 'cancel')),
                ('lot_id.name', 'in', unique_serials),
            ]).mapped('lot_id.name')
        )

        added, not_found, already_scanned, in_progress = [], [], [], []
        lines_to_create = []

        for serial in unique_serials:
            lot = warehouse_lot_map.get(serial)
            if not lot:
                not_found.append(serial)
            elif serial in existing_serials:
                already_scanned.append(serial)
            elif serial in in_progress_lot_names:
                in_progress.append(serial)
            else:
                lines_to_create.append({
                    'wizard_id': self.id,
                    'serial_number': serial,
                    'product_id': lot.product_id.id,
                    'lot_id': lot.id,
                    'qty': 1.0,
                })
                existing_serials.add(serial)
                added.append(serial)

        if lines_to_create:
            self.env['sale.barcode.scan.line'].create(lines_to_create)

        # Build summary
        parts = []
        if added:
            parts.append(_("✅ Added (%d):\n%s") % (len(added), "\n".join(added)))
        if not_found:
            warehouse_name = self.sale_order_id.warehouse_id.name or ''
            parts.append(_("❌ Not found in warehouse %s (%d):\n%s") % (warehouse_name, len(not_found), "\n".join(not_found)))
        if already_scanned:
            parts.append(_("⚠️ Already scanned (%d):\n%s") % (len(already_scanned), "\n".join(already_scanned)))
        if in_progress:
            parts.append(_("⚠️ In pending transfer (%d):\n%s") % (len(in_progress), "\n".join(in_progress)))
        if file_dups:
            parts.append(_("🔁 Duplicate in file (%d):\n%s") % (len(file_dups), "\n".join(file_dups)))

        self.write({
            'import_file': False,
            'import_filename': False,
            'import_summary': "\n\n".join(parts) if parts else _("No serials processed."),
        })
        return self._reopen()

    # ── Confirm wizard ─────────────────────────────────────────────────────────

    def action_submit(self):
        """Confirm wizard and add to Sale Order"""
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("No items scanned!"))
        product_data = {}
        all_scanned_serials = []
        for line in self.line_ids:
            pid = line.product_id.id
            if pid not in product_data:
                product_data[pid] = {
                    'product_id': line.product_id,
                    'qty': 0.0,
                    'serials': []
                }
            product_data[pid]['qty'] += line.qty
            product_data[pid]['serials'].append(line.serial_number)
            all_scanned_serials.append(line.serial_number)
        order = self.sale_order_id
        if all_scanned_serials:
            existing_serials = []
            for so_line in order.order_line:
                if so_line.scanned_serial_ids and isinstance(so_line.scanned_serial_ids, str):
                    serial_list = [s.strip() for s in so_line.scanned_serial_ids.split(',') if s.strip()]
                    existing_serials.extend(serial_list)
            duplicate_serials = set(all_scanned_serials) & set(existing_serials)
            if duplicate_serials:
                raise UserError(_(
                    "The following serial number(s) are already used in this Sale Order:\n\n%s"
                ) % "\n".join(sorted(duplicate_serials)))
        for data in product_data.values():
            product = data['product_id']
            qty = data['qty']
            serials_str = ", ".join(data['serials'])
            existing_line = order.order_line.filtered(lambda l: l.product_id == product)
            if existing_line:
                existing_line.write({
                    'product_uom_qty': existing_line.product_uom_qty + qty,
                    'scanned_serial_ids': (existing_line.scanned_serial_ids + ", " + serials_str)
                    if existing_line.scanned_serial_ids else serials_str,
                })
            else:
                order.order_line.create({
                    'order_id': order.id,
                    'product_id': product.id,
                    'product_uom_qty': qty,
                    'scanned_serial_ids': serials_str,
                })
        return {'type': 'ir.actions.act_window_close'}


class BarcodeScanLine(models.TransientModel):
    _name = 'sale.barcode.scan.line'
    _description = 'Scan Wizard Line'

    wizard_id = fields.Many2one('sale.barcode.scan.wizard', ondelete='cascade')
    serial_number = fields.Char(string="Serial Number", required=True)
    product_id = fields.Many2one('product.product', string="Product", required=True)
    lot_id = fields.Many2one('stock.lot', string="Lot/Serial")
    qty = fields.Float(string="Quantity", default=1.0, required=True)
