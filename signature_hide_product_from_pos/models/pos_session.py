# -*- coding: utf-8 -*-
from odoo import models, fields, api


class PosSession(models.Model):
    _inherit = 'pos.session'

    hide_product_pos_ids = fields.One2many(
        'hide.product.pos',
        'pos_session_id',
        string='Hidden Products Configuration',
        readonly=True
    )

    hide_product_count = fields.Integer(
        string='Hidden Products Count',
        compute='_compute_hide_product_count'
    )

    @api.depends('hide_product_pos_ids.product_ids')
    def _compute_hide_product_count(self):
        """Compute total number of hidden products in this session"""
        for session in self:
            total = sum(len(config.product_ids) for config in session.hide_product_pos_ids if config.active)
            session.hide_product_count = total

    def _load_pos_data_models(self, config_id):
        """Add our custom model to POS models to load"""
        models = super()._load_pos_data_models(config_id)
        models.append('hide.product.pos')
        return models

    def action_view_hidden_products(self):
        """Action to view hidden products for this session"""
        self.ensure_one()
        return {
            'name': f'Hidden Products - {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'hide.product.pos',
            'view_mode': 'list,form,kanban',
            'domain': [('pos_session_id', '=', self.id)],
            'context': {
                'default_pos_session_id': self.id,
                'default_pos_config_id': self.config_id.id,
            },
        }

    def get_hidden_product_ids(self):
        """Get list of hidden product IDs for this session - for POS refresh"""
        self.ensure_one()
        hidden_configs = self.env['hide.product.pos'].search([
            ('pos_session_id', '=', self.id),
            ('active', '=', True)
        ])

        product_ids = []
        for config in hidden_configs:
            product_ids.extend(config.product_ids.ids)

        return list(set(product_ids))
