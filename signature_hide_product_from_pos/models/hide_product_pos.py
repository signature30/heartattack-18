# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class HideProductPos(models.Model):
    _name = 'hide.product.pos'
    _description = 'Hide Product from POS'
    _rec_name = 'pos_config_id'
    _inherit = ['pos.load.mixin', 'mail.thread', 'mail.activity.mixin']
    
    pos_config_id = fields.Many2one(
        'pos.config',
        string='Point of Sale',
        required=True,
        ondelete='cascade',
        help='Select the Point of Sale configuration'
    )
    
    pos_session_id = fields.Many2one(
        'pos.session',
        string='POS Session',
        required=True,
        domain="[('config_id', '=', pos_config_id), ('state', '=', 'opened')]",
        ondelete='cascade',
        help='Select the active POS session'
    )
    
    product_ids = fields.Many2many(
        'product.product',
        'hide_product_pos_product_rel',
        'hide_product_id',
        'product_id',
        string='Products to Hide',
        domain="[('available_in_pos', '=', True)]",
        required=True,
        help='Select products to hide from the POS session'
    )
    
    active = fields.Boolean(
        string='Active',
        default=True,
        tracking=True,
        help='If unchecked, this configuration will be ignored'
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        related='pos_config_id.company_id',
        store=True,
        readonly=True
    )

    product_count = fields.Integer(
        string='Hidden Products Count',
        compute='_compute_product_count',
        store=False
    )

    session_state = fields.Selection(
        related='pos_session_id.state',
        string='Session Status',
        store=False,
        readonly=True
    )

    @api.depends('product_ids')
    def _compute_product_count(self):
        """Compute the number of hidden products"""
        for record in self:
            record.product_count = len(record.product_ids)
    
    @api.constrains('pos_session_id', 'product_ids')
    def _check_duplicate_products(self):
        """Prevent duplicate product hiding configurations for the same session"""
        for record in self:
            if not record.pos_session_id or not record.product_ids:
                continue
                
            # Check for duplicate configurations
            domain = [
                ('pos_session_id', '=', record.pos_session_id.id),
                ('id', '!=', record.id),
                ('active', '=', True)
            ]
            existing = self.search(domain)
            
            if existing:
                for existing_record in existing:
                    common_products = set(record.product_ids.ids) & set(existing_record.product_ids.ids)
                    if common_products:
                        product_names = record.product_ids.browse(list(common_products)).mapped('name')
                        raise ValidationError(
                            f"The following products are already configured to be hidden in this session: {', '.join(product_names)}"
                        )
    
    @api.onchange('pos_config_id')
    def _onchange_pos_config_id(self):
        """Clear session when POS config changes"""
        self.pos_session_id = False
        
    def name_get(self):
        """Custom name display"""
        result = []
        for record in self:
            name = f"{record.pos_config_id.name} - {record.pos_session_id.name if record.pos_session_id else 'No Session'}"
            result.append((record.id, name))
        return result

    @api.model
    def _load_pos_data_domain(self, data):
        """Define which records to load for POS"""
        session_id = data.get('pos.session', {}).get('data', [{}])[0].get('id')
        if session_id:
            return [
                ('pos_session_id', '=', session_id),
                ('active', '=', True)
            ]
        return []

    @api.model
    def _load_pos_data_fields(self, config_id):
        """Define which fields to load"""
        return ['product_ids']
