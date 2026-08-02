from odoo import models, fields, api


class PosConfig(models.Model):
    _inherit = 'pos.config'

    long_void = fields.Boolean(
        string='Enable Long Void',
        default=False,
        help='Enable long void functionality. When enabled, users can choose between '
             'short void (normal refund) or long void (refund + scrap picking) for each refund.'
    )

    long_void_operation_type_id = fields.Many2one(
        'stock.picking.type',
        string='Long Void Operation Type',
        domain="[('code', '=', 'internal'), ('company_id', '=', company_id)]",
        help='The operation type to use when creating scrap pickings for long void refunds. '
             'When a user selects "Long Void", an additional scrap picking will be created using this operation type.'
    )


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    long_void = fields.Boolean(related='pos_config_id.long_void', string='Enable Long Void', readonly=False)
    long_void_operation_type_id = fields.Many2one(related='pos_config_id.long_void_operation_type_id', string='Scrap Operation Type', readonly=False)