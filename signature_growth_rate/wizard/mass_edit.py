from odoo import _, api, fields, models
from odoo.exceptions import UserError


class MassEdit(models.TransientModel):
    _name = 'mass.edit'
    _description = 'Mass Edit Growth Rates'

    current_percentage = fields.Float(
        string='Current Percentage',
        required=True,
        help='The current growth rate percentage to be edited.'
    )

    new_percentage = fields.Float(
        string='New Percentage',
        required=True,
        help='The new growth rate percentage to be applied.'
    )

    default_operation_type_id = fields.Many2one(
        comodel_name='stock.picking.type',
        string='Default Operation Type',
        help='Default operation type to use when creating RFQs from stock inventory adjustments.',
        domain=[('code', '=', 'incoming')],
        default=lambda self: self.env.user.default_operation_type_id,
    )


    def action_mass_edit(self):
        if not self.default_operation_type_id:
            raise UserError(_("You do not have a default operation type"))
        product_ids = self.env['growth.rate'].search([
            ('rate', '=', self.current_percentage),
            ('operation_type_id', '=', self.default_operation_type_id.id)
        ])
        if not product_ids:
            raise UserError(_("No products found with the specified growth rate."))

        product_ids.write({
            'rate': self.new_percentage,
            'operation_type_id': self.default_operation_type_id.id,
        })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
