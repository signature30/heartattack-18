from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _action_confirm(self):
        """Override to assign scanned serials to stock moves"""
        for order in self:
            missing = [
                line.product_id.display_name
                for line in order.order_line
                if line.product_id.tracking == 'serial' and not line.scanned_serial_ids
            ]
            if missing:
                raise UserError(_(
                    "The following serial-tracked product(s) have no scanned serial numbers:\n\n%s\n\n"
                    "Please scan their serial numbers before confirming."
                ) % "\n".join(missing))
        res = super()._action_confirm()
        for order in self:
            order.picking_ids.filtered(
                lambda p: p.state not in ('done', 'cancel')
            ).action_assign()
            for line in order.order_line:
                if not line.scanned_serial_ids:
                    continue
                moves = line.move_ids.filtered(lambda m: m.state not in ('done', 'cancel'))
                serials = [s.strip() for s in line.scanned_serial_ids.split(',') if s.strip()]
                if not serials:
                    continue
                self._assign_serials_to_moves(line, moves, serials)
        return res

    def _assign_serials_to_moves(self, sale_line, moves, serials):
        """Assign serials to stock.move.line"""
        lots = self.env['stock.lot'].search([('name', 'in', serials)])
        lot_dict = {lot.name: lot for lot in lots}
        move_lines_to_create = []
        for move in moves:
            remaining_serials = serials.copy()
            for ml in move.move_line_ids:
                if remaining_serials:
                    serial = remaining_serials.pop(0)
                    lot = lot_dict.get(serial)
                    if lot:
                        ml.lot_id = lot.id
                        ml.quantity = 1

            while remaining_serials:
                serial = remaining_serials.pop(0)
                lot = lot_dict.get(serial)
                if lot:
                    move_lines_to_create.append({
                        'move_id': move.id,
                        'product_id': move.product_id.id,
                        'product_uom_id': move.product_uom.id,
                        'location_id': move.location_id.id,
                        'location_dest_id': move.location_dest_id.id,
                        'lot_id': lot.id,
                        'qty_done': 1,
                        'quantity': 1,
                    })

        if move_lines_to_create:
            self.env['stock.move.line'].create(move_lines_to_create)

    def action_open_barcode_wizard(self):
        """Open Barcode Scanner Wizard"""
        self.ensure_one()

        if self.state != 'draft':
            raise UserError(_("Barcode scanning is only allowed on Draft orders."))

        wizard = self.env['sale.barcode.scan.wizard'].create({'sale_order_id': self.id})
        return {
            'name': _('Barcode Scanner'),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.barcode.scan.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    scanned_serial_ids = fields.Char(
        string="Scanned Serials",
        help="Comma separated serial numbers for this line"
    )

    scanned_lot_ids = fields.Many2many(
        'stock.lot', 
        string="Scanned Serial Lots",
        help="Technical field to link actual lots"
    )

    def action_show_serials(self):
        self.ensure_one()
        if not self.scanned_serial_ids:
            raise UserError(_("No serial numbers scanned for this line."))

        serial_list = [s.strip() for s in self.scanned_serial_ids.split(',') if s.strip()]
        wizard = self.env['sale.serial.view.wizard'].create({
            'order_line_id': self.id,
            'line_ids': [(0, 0, {
                'serial_number': serial,
                'product_id': self.product_id.id,
            }) for serial in serial_list],
        })
        return {
            'name': _('Scanned Serials (%s)') %  self.product_id.display_name,
            'type': 'ir.actions.act_window',
            'res_model': 'sale.serial.view.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }