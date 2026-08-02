from odoo import api, fields,models, _

class PosOrder(models.Model):
    _inherit = 'pos.order'

    pos_order_type = fields.Many2one('pos.order.type', string='Order Type')

    @api.model
    def _order_fields(self, ui_order):
        """Process order fields from POS UI"""
        order_fields = super()._order_fields(ui_order)
        
        # Get order type from UI order
        order_type_id = ui_order.get('pos_order_type', False)
        
        # If no order type in UI order, try to get default from session
        if not order_type_id:
            session_id = ui_order.get('pos_session_id')
            if session_id:
                session = self.env['pos.session'].browse(session_id)
                if session.config_id.pos_default_order_type_id:
                    order_type_id = session.config_id.pos_default_order_type_id.id
        
        # Set order type
        if order_type_id:
            order_fields['pos_order_type'] = order_type_id        
        return order_fields
    
    def _export_for_ui(self, order):
        """Export order data for UI (when loading existing orders)"""
        result = super()._export_for_ui(order)
        result['pos_order_type'] = order.pos_order_type.id if order.pos_order_type else False
        result['pos_order_type_name'] = order.pos_order_type.name if order.pos_order_type else False
        return result

class PosSession(models.Model):
    _inherit = 'pos.session'
    
    def _loader_params_pos_order(self):
        """Add pos_order_type to loaded fields when syncing orders"""
        result = super()._loader_params_pos_order()
        if 'pos_order_type' not in result['search_params']['fields']:
            result['search_params']['fields'].append('pos_order_type')
        return result
    
    def _pos_ui_models_to_load(self):
        """Load pos.order.type model for the popup"""
        result = super()._pos_ui_models_to_load()
        result.append('pos.order.type')
        return result
    
    def _loader_params_pos_order_type(self):
        """Load order types for selection in popup"""
        return {
            'search_params': {
                'domain': [],
                'fields': ['id', 'name'],
            }
        }
    
    def _get_pos_ui_pos_order_type(self, params):
        """Load order types"""
        return self.env['pos.order.type'].search_read(**params['search_params'])