from odoo import api, fields, models

class PosOrderType(models.Model):
    _name = "pos.order.type"
    
    name = fields.Char(string='Name', required=True)
    type = fields.Selection([('in','Dine In'),('away','Take Away'),('delv','Delivery')], required=True)

    @api.model
    def _load_pos_data_fields(self, config_id):
        return ['name','type']

    def _load_pos_data(self, data):
        fields = self._load_pos_data_fields(data['pos.config']['data'][0]['id'])
        return {
            'data': self.search_read([], fields, load=False),
            'fields': fields,
        }

class PosSession(models.Model):
    _inherit = 'pos.session'

    @api.model
    def _load_pos_data_models(self, config_id):
        """Add pos.order.type to models loaded in POS"""
        models = super()._load_pos_data_models(config_id)
        models.append('pos.order.type')
        return models
