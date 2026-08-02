from odoo import models, fields, api, _
from odoo.exceptions import AccessError

class StockPicking(models.Model):
    _inherit = "stock.picking"

    picking_type_id_domain = fields.Binary(string="Operation Type Domain", readonly=True, store=False, compute="_compute_picking_type_id_domain")
    can_validate_picking_type = fields.Boolean(string="Can Validate Operation Type", readonly=True, store=False, compute="_compute_can_validate_picking_type")

    @api.model
    def _get_user_picking_type_id_domain(self):
        user = self.env.user
        if(user.select_picking_types):
            return [("code", "in", ("incoming", "outgoing", "internal"))] + (user.select_picking_type_ids and [("id", "in", user.select_picking_type_ids.ids)] or [])
        else:
            return [(0, "=", 1)]

    @api.model
    def default_get(self, fields_list):
        result = super(StockPicking, self).default_get(fields_list)
        user = self.env.user
        if("picking_type_id" in result and (not user.select_picking_types or user.select_picking_types and user.select_picking_type_ids and not result["picking_type_id"] in user.select_picking_type_ids.ids)):
            del result["picking_type_id"]
        result["picking_type_id_domain"] = self._get_user_picking_type_id_domain()
        return result

    def _compute_picking_type_id_domain(self):
        picking_type_id_domain = self._get_user_picking_type_id_domain()
        for record in self:
            record.picking_type_id_domain = picking_type_id_domain

    @api.depends("picking_type_id")
    def _compute_can_validate_picking_type(self):
        user = self.env.user
        picking_types = user.validate_picking_type_ids
        if(user.validate_picking_types):
            if(not picking_types):
                self.can_validate_picking_type = True
            else:
                for record in self:
                    record.can_validate_picking_type = record.picking_type_id in picking_types
        else:
            self.can_validate_picking_type = False

    def _check_can_validate_picking_type(self, raise_exception=True):
        if(not self):
            return
        if(all(record.can_validate_picking_type for record in self)):
            return True
        elif(raise_exception):
            raise AccessError(_("You are not authorized for this action!"))
        return False

    def button_validate(self):
        self._check_can_validate_picking_type()
        return super(StockPicking, self).button_validate()

    @api.model
    def _apply_picking_type_access_control_view_mods(self, arch):
        for tag in arch.xpath("//button[@name='button_validate']"):
            if(tag.attrib.get("invisible", "").strip()):
                tag.attrib["invisible"] += " or not can_validate_picking_type"
            else:
                tag.attrib["invisible"] = "not can_validate_picking_type"

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        arch, view = super(StockPicking, self)._get_view(view_id=view_id, view_type=view_type, options=options)
        if(view_type == "form"):
            self._apply_picking_type_access_control_view_mods(arch)
        return arch, view