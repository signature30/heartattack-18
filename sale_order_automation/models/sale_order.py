from odoo import api, fields, models,exceptions, _


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def action_confirm(self):
        #imediate_obj = self.env['stock.immediate.transfer']
        res = super(SaleOrder,self).action_confirm()
        for order in self:
            order.check_order_line_quantities()
            warehouse = order.warehouse_id
            if warehouse.is_delivery_set_to_done and order.picking_ids: 
                for picking in order.picking_ids:
                    picking.sudo().action_assign()
                    picking.sudo().action_confirm()
                    for mv in picking.move_ids_without_package:
                        mv.quantity = mv.product_uom_qty
                    picking.sudo().with_context(skip_backorder=True, skip_sms=True).button_validate()
                    # picking.action_done()
                    # imediate_rec = imediate_obj.create({'pick_ids': [(4, order.picking_ids.id)]})
                    # imediate_rec.process()

            if warehouse.create_invoice and not order.invoice_ids:
                order._create_invoices()

            if warehouse.validate_invoice and order.invoice_ids:
                for invoice in order.invoice_ids:
                    invoice.sudo().action_post()

        return res

    def check_order_line_quantities(self):
        message = ""
        for line in self.order_line.filtered(lambda l: l.product_id.type == 'product'):
            product_uom_qty = line.product_uom_qty
            product_qty = line.product_uom._compute_quantity(product_uom_qty, line.product_id.uom_id) if line.product_uom != line.product_id.uom_id else product_uom_qty
            if product_qty > line.product_id.with_context(warehouse=self.warehouse_id.id).qty_available:
                message += _("Product %s is not available in stock. \n" %line.product_id.name)
        if message:
            raise exceptions.ValidationError(message)
