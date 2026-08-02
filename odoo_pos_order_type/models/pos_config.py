from odoo import models, fields, api, _

class PosConfig(models.Model):
    _inherit = 'pos.config'

    allow_pos_order_type = fields.Boolean(string='Enable Order Types', help='set order type in pos order')
    pos_order_type_ids = fields.Many2many('pos.order.type', 'pos_order_type_rel', 'config_id', 'order_type_id', string='Order Types')
    pos_default_order_type_id = fields.Many2one('pos.order.type', string='Default Order Type')
    pos_order_type_mandatory = fields.Boolean(string='Order Type Mandatory')


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    allow_pos_order_type = fields.Boolean(related='pos_config_id.allow_pos_order_type', string='Enable Order Types', readonly=False)
    pos_order_type_ids = fields.Many2many(related='pos_config_id.pos_order_type_ids', string='Order Types', readonly=False)
    pos_default_order_type_id = fields.Many2one(related='pos_config_id.pos_default_order_type_id', string='Defautl Order Type', readonly=False)
    pos_order_type_mandatory = fields.Boolean(related='pos_config_id.pos_order_type_mandatory', string='Order Type Mandatory', readonly=False)
