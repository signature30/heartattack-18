# -*- coding: utf-8 -*-
from odoo import models, api
from odoo.osv import expression
import logging

_logger = logging.getLogger(__name__)


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def _get_hidden_product_ids_for_session(self, session_id):
        """Get list of hidden product IDs for a given session"""
        if not session_id:
            return []

        # Get all active hide configurations for this session
        hidden_configs = self.env['hide.product.pos'].search([
            ('pos_session_id', '=', session_id),
            ('active', '=', True)
        ])

        # Collect all hidden product IDs
        hidden_product_ids = []
        for config in hidden_configs:
            hidden_product_ids.extend(config.product_ids.ids)

        # Remove duplicates
        return list(set(hidden_product_ids))

    @api.model
    def _load_pos_data_domain(self, data):
        """Override to exclude hidden products for the current POS session"""
        domain = super()._load_pos_data_domain(data)

        try:
            _logger.info("=== HIDE PRODUCTS: _load_pos_data_domain called ===")

            # Get the current session ID from the loaded data
            session_data = data.get('pos.session', {})

            if isinstance(session_data, dict):
                data_list = session_data.get('data', [])
                if data_list and len(data_list) > 0:
                    session_id = data_list[0].get('id')
                    _logger.info(f"Session ID: {session_id}")

                    if session_id:
                        hidden_product_ids = self._get_hidden_product_ids_for_session(session_id)

                        if hidden_product_ids:
                            domain = expression.AND([domain, [('id', 'not in', hidden_product_ids)]])
                            _logger.info(f"✓ Hiding {len(hidden_product_ids)} products: {hidden_product_ids}")
                        else:
                            _logger.info("No products to hide for this session")

        except Exception as e:
            _logger.error(f"Error in _load_pos_data_domain: {e}", exc_info=True)

        return domain

    @api.model
    def _load_pos_data(self, data):
        """Override to add logging and ensure hidden products are filtered"""
        _logger.info("=== HIDE PRODUCTS: _load_pos_data called ===")

        # Get session ID
        session_id = data.get('pos.session', {}).get('data', [{}])[0].get('id')
        hidden_product_ids = self._get_hidden_product_ids_for_session(session_id)

        if hidden_product_ids:
            _logger.info(f"Will hide {len(hidden_product_ids)} products from session {session_id}")

        # Call parent to get the products
        result = super()._load_pos_data(data)

        # Filter out hidden products from the result
        if hidden_product_ids and result.get('data'):
            original_count = len(result['data'])
            result['data'] = [p for p in result['data'] if p['id'] not in hidden_product_ids]
            filtered_count = original_count - len(result['data'])
            _logger.info(f"✓ Filtered {filtered_count} hidden products from POS load (was {original_count}, now {len(result['data'])})")

        return result
