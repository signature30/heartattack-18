from odoo import _, api, fields, models


class GrowthRate(models.Model):
    _name = 'growth.rate'
    _description = 'Growth Rate'

    _sql_constraints = [
        ('unique_product_operation', 'UNIQUE(product_id, operation_type_id)', 'The combination of Product and Operation Type must be unique for each growth rate.'),
    ]
    

    name = fields.Char(
        string='Name',
        compute='_compute_name',
        store=True,
    )

    product_id = fields.Many2one(
        comodel_name='product.product',
        string='Product',
        required=True,
        ondelete='cascade',
        domain=[('is_storable', '=', True)],
    )

    category_id = fields.Many2one(
        comodel_name='product.category',
        string='Product Category',
        related='product_id.categ_id',
        store=True,
    )

    rate = fields.Float(
        string='Growth Rate',
        required=True,
        help='The growth rate of the product in percentage.',
    )

    operation_type_id = fields.Many2one(
        comodel_name='stock.picking.type',
        string='Default Operation Type',
        domain=[('code', '=', 'incoming')],
        default=lambda self: self.env.user.default_operation_type_id,
        required=True,
    )


    @api.depends('product_id', 'operation_type_id')
    def _compute_name(self):
        for record in self:
            product_name = record.product_id.name or _('Unknown Product')
            operation_type_name = record.operation_type_id.name or _('Unknown Operation Type')
            record.name = f"{product_name} - {operation_type_name} ({record.rate}%)"

