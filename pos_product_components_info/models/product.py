from odoo import models, fields, api
from odoo.exceptions import UserError

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    component_info = fields.Text('Components Information')

    @api.model
    def _load_pos_data_fields(self, config_id):
        """Makes the POS load this model."""
        res = super()._load_pos_data_fields(config_id)
        res += ["component_info"]
        return res


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model
    def _load_pos_data_fields(self, config_id):
        """Makes the POS load this model."""
        res = super()._load_pos_data_fields(config_id)
        res += ["component_info"]
        return res