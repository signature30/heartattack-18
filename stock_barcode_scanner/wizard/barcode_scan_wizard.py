import base64
import csv
import io

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class StockBarcodeScanWizard(models.TransientModel):
    _name = 'stock.barcode.scan.wizard'
    _description = 'Stock Barcode Scan Wizard'

    picking_id = fields.Many2one('stock.picking', required=True, ondelete='cascade')
    scan_field = fields.Text(string='Scan Serial / Barcode')
    line_ids = fields.One2many('stock.barcode.scan.line', 'wizard_id', string='Scanned Lines')

    lot_ids = fields.Many2many('stock.lot', string='Serial Numbers')
    available_lot_ids = fields.Many2many('stock.lot', compute='_compute_available_lot_ids')

    import_file = fields.Binary(string='Import File', attachment=False)
    import_filename = fields.Char(string='Filename')
    import_summary = fields.Text(string='Import Result', readonly=True)

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _source_locations(self):
        loc = self.picking_id.location_id
        if not loc:
            return self.env['stock.location']
        return self.env['stock.location'].search([('id', 'child_of', loc.id)])

    @api.depends('picking_id')
    def _compute_available_lot_ids(self):
        for rec in self:
            locations = rec._source_locations()
            if not locations:
                rec.available_lot_ids = False
                continue
            quants = self.env['stock.quant'].search([
                ('location_id', 'in', locations.ids),
                ('quantity', '>', 0),
                ('lot_id', '!=', False),
            ])
            rec.available_lot_ids = quants.mapped('lot_id')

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

        loc = self.picking_id.location_id
        locations = self.env['stock.location'].search([
            ('id', 'child_of', loc.id),
        ]) if loc else None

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
                    'message': _('Not found in %s') % loc.complete_name,
                }}
        elif not lot or not lot.product_qty:
            return {'warning': {'title': _('Not Found'), 'message': _('Serial number not found: %s') % serial}}

        if self.env['stock.move.line'].search([
            ('lot_id', '=', lot.id),
            ('state', 'not in', ('done', 'cancel')),
        ], limit=1):
            return {'warning': {'title': _('In Transfer'), 'message': _("'%s' is already in a pending transfer.") % serial}}
        if lot.product_id.tracking != 'serial':
            return {'warning': {'title': _('Invalid Product'), 'message': _("'%s' is not tracked by Serial Number") % lot.product_id.name_get()[0][1]}}
        if self.line_ids.filtered(lambda l: l.serial_number == serial):
            return {'warning': {'title': _('Already Scanned'), 'message': _("'%s' has already been scanned.") % serial}}

        wizard_id = self._origin.id
        if isinstance(wizard_id, int):
            new_line = self.env['stock.barcode.scan.line'].create({
                'wizard_id': wizard_id,
                'serial_number': serial,
                'product_id': lot.product_id.id,
                'lot_id': lot.id,
            })
            self.line_ids = self.line_ids | new_line
        else:
            self.line_ids = [(0, 0, {
                'serial_number': serial,
                'product_id': lot.product_id.id,
                'lot_id': lot.id,
            })]

    # ── Manual lot selection ───────────────────────────────────────────────────

    def action_add_lots(self):
        self.ensure_one()
        if not self.lot_ids:
            raise UserError(_("Please select at least one serial number."))

        existing = {l.lot_id.id for l in self.line_ids if l.lot_id}
        in_progress = set(self.env['stock.move.line'].search([
            ('lot_id', 'in', self.lot_ids.ids),
            ('state', 'not in', ('done', 'cancel')),
        ]).mapped('lot_id').ids)

        lines_to_create = []
        for lot in self.lot_ids:
            if lot.id in existing or lot.id in in_progress:
                continue
            lines_to_create.append({
                'wizard_id': self.id,
                'serial_number': lot.name,
                'product_id': lot.product_id.id,
                'lot_id': lot.id,
            })

        if not lines_to_create:
            raise UserError(_("All selected serial numbers are already scanned or in a pending transfer."))

        self.env['stock.barcode.scan.line'].create(lines_to_create)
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

        seen, unique_serials, file_dups = set(), [], []
        for s in raw_serials:
            if s in seen:
                file_dups.append(s)
            else:
                seen.add(s)
                unique_serials.append(s)

        locations = self._source_locations()
        if locations:
            quants = self.env['stock.quant'].search([
                ('location_id', 'in', locations.ids),
                ('quantity', '>', 0),
                ('lot_id', '!=', False),
            ])
            lot_map = {lot.name: lot for lot in quants.mapped('lot_id')}
        else:
            lot_map = {}

        existing_serials = {l.serial_number for l in self.line_ids}
        in_progress_names = set(self.env['stock.move.line'].search([
            ('state', 'not in', ('done', 'cancel')),
            ('lot_id.name', 'in', unique_serials),
        ]).mapped('lot_id.name'))

        added, not_found, already_scanned, in_progress = [], [], [], []
        lines_to_create = []

        for serial in unique_serials:
            lot = lot_map.get(serial)
            if not lot:
                not_found.append(serial)
            elif serial in existing_serials:
                already_scanned.append(serial)
            elif serial in in_progress_names:
                in_progress.append(serial)
            else:
                lines_to_create.append({
                    'wizard_id': self.id,
                    'serial_number': serial,
                    'product_id': lot.product_id.id,
                    'lot_id': lot.id,
                })
                existing_serials.add(serial)
                added.append(serial)

        if lines_to_create:
            self.env['stock.barcode.scan.line'].create(lines_to_create)

        parts = []
        if added:
            parts.append(_("✅ Added (%d):\n%s") % (len(added), "\n".join(added)))
        if not_found:
            loc_name = self.picking_id.location_id.complete_name or ''
            parts.append(_("❌ Not found in %s (%d):\n%s") % (loc_name, len(not_found), "\n".join(not_found)))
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
        self.ensure_one()
        if not self.line_ids:
            raise UserError(_("No serials scanned!"))

        picking = self.picking_id

        # Validate: no serial already present in any move line of this picking
        existing_lot_ids = set(picking.move_line_ids.mapped('lot_id').ids)
        duplicates = [
            line.serial_number for line in self.line_ids
            if line.lot_id and line.lot_id.id in existing_lot_ids
        ]
        if duplicates:
            raise UserError(_(
                "The following serial number(s) are already in this transfer:\n\n%s"
            ) % "\n".join(duplicates))

        # Group lines by product
        product_lots = {}
        for line in self.line_ids:
            pid = line.product_id.id
            if pid not in product_lots:
                product_lots[pid] = {'product': line.product_id, 'lots': []}
            product_lots[pid]['lots'].append(line.lot_id)

        for pid, data in product_lots.items():
            product = data['product']
            lots = data['lots']

            existing_move = picking.move_ids.filtered(
                lambda m: m.product_id.id == pid and m.state not in ('done', 'cancel')
            )

            if existing_move:
                move = existing_move[0]
                # Do NOT touch product_uom_qty — increasing demand on a confirmed/assigned
                # picking triggers _action_assign which reserves random available lots.
            else:
                move = self.env['stock.move'].create({
                    'name': product.display_name,
                    'product_id': product.id,
                    'product_uom': product.uom_id.id,
                    'product_uom_qty': len(lots),
                    'picking_id': picking.id,
                    'location_id': picking.location_id.id,
                    'location_dest_id': picking.location_dest_id.id,
                })
                move._action_confirm()
                # _action_confirm may auto-reserve random lots; remove them so only
                # the manually scanned lots are assigned below.
                move.move_line_ids.unlink()

            for lot in lots:
                self.env['stock.move.line'].create({
                    'move_id': move.id,
                    'picking_id': picking.id,
                    'product_id': product.id,
                    'product_uom_id': product.uom_id.id,
                    'location_id': picking.location_id.id,
                    'location_dest_id': picking.location_dest_id.id,
                    'lot_id': lot.id,
                    'quantity': 1,
                })

        return {'type': 'ir.actions.act_window_close'}


class StockBarcodeScanLine(models.TransientModel):
    _name = 'stock.barcode.scan.line'
    _description = 'Stock Barcode Scan Wizard Line'

    wizard_id = fields.Many2one('stock.barcode.scan.wizard', ondelete='cascade')
    serial_number = fields.Char(string='Serial Number', required=True)
    product_id = fields.Many2one('product.product', string='Product', required=True)
    lot_id = fields.Many2one('stock.lot', string='Lot/Serial')
