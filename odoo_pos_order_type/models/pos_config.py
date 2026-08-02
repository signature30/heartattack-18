from odoo import models, fields, api, _

class PosConfig(models.Model):
    _inherit = 'pos.config'

    allow_pos_order_type = fields.Boolean(string='Enable Order Types', help='set order type in pos order')
    pos_order_type_ids = fields.Many2many('pos.order.type', 'pos_order_type_rel', 'config_id', 'order_type_id', string='Order Types')
    pos_default_order_type_id = fields.Many2one('pos.order.type', string='Defautl Order Type', domain="[('id','in',pos_order_type_ids)]")

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    allow_pos_order_type = fields.Boolean(related='pos_config_id.allow_pos_order_type', string='Enable Order Types', readonly=False)
    pos_order_type_ids = fields.Many2many(related='pos_config_id.pos_order_type_ids', string='Order Types', readonly=False)
    pos_default_order_type_id = fields.Many2one(related='pos_config_id.pos_default_order_type_id', string='Defautl Order Type', readonly=False)

    @api.model
    def set_values(self):
        super().set_values()
        configs = self.env['pos.config'].search([])
        for config in configs:
            config.write({
                'allow_pos_order_type': self.allow_pos_order_type,
                'pos_order_type_ids': self.pos_order_type_ids,
                'pos_default_order_type_id': self.pos_default_order_type_id,
            })
