from odoo import api, fields,models, _

class PosOrder(models.Model):
    _inherit = 'pos.order'

    pos_order_type = fields.Many2one('pos.order.type', string='Order Type', ondelete='set null')
    
    @api.model
    def _order_fields(self, ui_order):
        order_fields = super()._order_fields(ui_order)
        pos_order_type = ui_order.get('pos_order_type', False)

        if isinstance(pos_order_type, dict):
            order_fields['pos_order_type'] = json.dumps(pos_order_type)
        else:
            order_fields['pos_order_type'] = pos_order_type
            
        return order_fields


class PosSession(models.Model):
    _inherit = 'pos.session'
    
    def _loader_params_pos_order(self):
        result = super()._loader_params_pos_order()
        result['search_params']['fields'].append('pos_order_type')
        return result