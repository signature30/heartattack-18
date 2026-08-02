from odoo import api, fields, models

class PosOrderType(models.Model):
    _name = "pos.order.type"
    
    name = fields.Char(string='Name', required=True)