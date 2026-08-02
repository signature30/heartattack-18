from odoo import models, fields, api

class ResUsers(models.Model):
    _inherit = "res.users"

    select_picking_types = fields.Boolean(string="Select Operation Types")
    validate_picking_types = fields.Boolean(string="Validate Operation Types")
    select_picking_type_ids = fields.Many2many(comodel_name="stock.picking.type", relation="res_users_stock_picking_type_select_rel", column1="user_id", column2="picking_type_id", string="Selectable Operation Types")
    validate_picking_type_ids = fields.Many2many(comodel_name="stock.picking.type", relation="res_users_stock_picking_type_validate_rel", column1="user_id", column2="picking_type_id", string="Validatable Operation Types")

    @api.constrains("select_picking_types", "select_picking_type_ids")
    def _check_clear_select_picking_type_ids(self):
        records = self.filtered_domain([("select_picking_types", '=', False), ("select_picking_type_ids", "!=", False)])
        if(records):
            records.select_picking_type_ids = False

    @api.constrains("validate_picking_types", "validate_picking_type_ids")
    def _check_clear_validate_picking_type_ids(self):
        records = self.filtered_domain([("validate_picking_types", '=', False), ("validate_picking_type_ids", "!=", False)])
        if(records):
            records.validate_picking_type_ids = False