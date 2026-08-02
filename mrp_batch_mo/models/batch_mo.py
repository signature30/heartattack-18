from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError

class MrpBatchMo(models.Model):
    _name = "mrp.batch.mo"
    _description = "Batch Manufacturing Order"
    _inherit = ["mail.thread"]
    _order = "id desc"

    name = fields.Char(default="New",readonly=True,copy=False,tracking=True)
    state = fields.Selection([("draft", "Draft"),("generated", "Generated")], default="draft", tracking=True)
    company_id = fields.Many2one("res.company",default=lambda self: self.env.company,required=True)
    picking_type_id = fields.Many2one("stock.picking.type",string="Operation Type",required=True)
    line_ids = fields.One2many("mrp.batch.mo.line","batch_id",string="BoM Lines")
    mo_ids = fields.Many2many("mrp.production",string="Generated MOs",readonly=True)
    mo_count = fields.Integer(compute="_compute_mo_count",string="Manufacturing Orders")

    @api.constrains('company_id')
    def _check_allowed_company(self):
        for rec in self:
            if rec.company_id.id not in self.env.context.get('allowed_company_ids', []):
                raise ValidationError("Company not allowed. Only active allowed companies are possoible to choose")

    def _compute_mo_count(self):
        for record in self:
            record.mo_count = len(record.mo_ids)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("mrp.batch.mo") or "New"
        return super().create(vals_list)

    def action_generate(self):
        self.ensure_one()
        if not self.line_ids:
            raise UserError("Please add at least one BoM line.")
        MrpProduction = self.env["mrp.production"]
        vals_list = []
        for line in self.line_ids:
            if line.quantity <= 0:
                raise UserError("Quantity must be greater than zero.")
            vals_list.append({
                "product_tmpl_id": line.bom_id.product_id.id,
                "bom_id": line.bom_id.id,
                "product_qty": line.quantity,
                "product_uom_id": line.uom_id.id,
                "picking_type_id": self.picking_type_id.id,
                "company_id": self.company_id.id,
                "origin": self.name,
            })
        created_mos = MrpProduction.create(vals_list)
        created_mos.action_confirm()
        created_mos.button_mark_done()
        self.mo_ids = [(6, 0, created_mos.ids)]
        self.state = "generated"
        return {
            "type": "ir.actions.act_window",
            "res_model": "mrp.production",
            "view_mode": "list,form",
            "domain": [("id", "in", created_mos.ids)],
        }

    def action_view_mos(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("mrp.mrp_production_action")
        action["domain"] = [("id", "in", self.mo_ids.ids)]
        action["context"] = {"default_origin": self.name}
        return action


class MrpBatchMoLine(models.Model):
    _name = "mrp.batch.mo.line"
    _description = "Batch MO Line"

    batch_id = fields.Many2one("mrp.batch.mo",required=True,ondelete="cascade")
    bom_id = fields.Many2one("mrp.bom",string="BoM",required=True,domain=[("type", "=", "normal")])
    uom_id = fields.Many2one("uom.uom",string="UoM",required=True)
    quantity = fields.Float(required=True, default=1.0)

    @api.onchange("bom_id")
    def _onchange_bom(self):
        if self.bom_id:
            self.uom_id = self.bom_id.product_uom_id
            self.quantity = self.bom_id.product_qty