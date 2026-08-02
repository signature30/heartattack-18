from odoo import models, fields, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    allow_scan_barcode = fields.Boolean(
        related='picking_type_id.allow_scan_barcode',
        store=False,
    )

    def action_open_barcode_wizard(self):
        self.ensure_one()
        if self.state in ('done', 'cancel'):
            raise UserError(_("Barcode scanning is not allowed on done or cancelled transfers."))

        wizard = self.env['stock.barcode.scan.wizard'].create({'picking_id': self.id})
        return {
            'name': _('Barcode Scanner'),
            'type': 'ir.actions.act_window',
            'res_model': 'stock.barcode.scan.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }
