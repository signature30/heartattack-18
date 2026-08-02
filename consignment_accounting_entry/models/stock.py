from odoo import models, fields, api, _
from odoo.exceptions import UserError

class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    is_consignment = fields.Boolean(string="Is Consignment", help="Check if this picking type is used for consignment operations.")
    consignment_per_line = fields.Boolean(string="Consignment per Line", help="Check if consignment is handled per line in this picking type.")


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    is_consignment = fields.Boolean(string="Is Consignment", related='picking_type_id.is_consignment')
    consignment_per_line = fields.Boolean(string="Consignment per Line", related='picking_type_id.consignment_per_line')

    def _action_done(self):
        if not self.is_consignment and not self.consignment_per_line:
            return super()._action_done()
        move_owners = {}
        for move in self.move_ids:
            if move.restrict_partner_id:
                move_owners[move.id] = move.restrict_partner_id.id
        res = super()._action_done()
        for move_id, owner_id in move_owners.items():
            move = self.env['stock.move'].browse(move_id)
            if move.exists() and owner_id:
                move.restrict_partner_id = owner_id
        for move_line in self.move_line_ids:
            move = move_line.move_id
            if move and move.restrict_partner_id:
                move_line.owner_id = move.restrict_partner_id.id

        self.move_ids.invalidate_recordset(['restrict_partner_id'])
        self.move_line_ids.invalidate_recordset(['owner_id'])
        owners = [l.restrict_partner_id.name for l in self.move_ids_without_package if l.restrict_partner_id]
        return res
    
class StockMove(models.Model):
    _inherit = 'stock.move'

    @api.onchange('product_id')
    def _onchange_product_id(self): 
        res = super()._onchange_product_id()
        if self.picking_type_id and self.picking_type_id.consignment_per_line:
            self.restrict_partner_id = self.product_id.categ_id.partner_id if self.product_id and self.product_id.categ_id else False
        return res

    def _prepare_move_line_vals(self, quantity=None, reserved_quant=None):
        vals = super()._prepare_move_line_vals(quantity=quantity, reserved_quant=reserved_quant)
        if (self.picking_id and 
            self.picking_id.consignment_per_line and 
            self.restrict_partner_id):
            vals['owner_id'] = self.restrict_partner_id.id
        return vals

    @api.model_create_multi
    def create(self, vals):
        res = super().create(vals)
        for move in res:
            if not move.restrict_partner_id:
                move._onchange_product_id()
        return res