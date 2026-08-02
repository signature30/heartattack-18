from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleSerialViewWizard(models.TransientModel):
    _name = 'sale.serial.view.wizard'
    _description = 'View and Delete Scanned Serials'

    order_line_id = fields.Many2one('sale.order.line', required=True, ondelete='cascade')
    line_ids = fields.One2many('sale.serial.view.line', 'wizard_id', string="Serials")

    def action_confirm(self):
        self.ensure_one()
        remaining = self.line_ids.mapped('serial_number')
        self.order_line_id.write({
            'scanned_serial_ids': ', '.join(remaining) if remaining else False,
            'product_uom_qty': len(remaining),
        })
        return {'type': 'ir.actions.act_window_close'}


class SaleSerialViewLine(models.TransientModel):
    _name = 'sale.serial.view.line'
    _description = 'Serial View Line'

    wizard_id = fields.Many2one('sale.serial.view.wizard', ondelete='cascade')
    serial_number = fields.Char(string="Serial Number", required=True, readonly=True)
    product_id = fields.Many2one('product.product', string="Product", readonly=True)
