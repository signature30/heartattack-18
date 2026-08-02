from odoo import models, fields, api


class CustomerCallCenter(models.Model):
    _name = 'customer.call.center'
    _description = 'Customer Call Center'
    _rec_name = 'customer_name'

    customer_name = fields.Char(string='Customer Name', required=True)
    address = fields.Text(string='Address')
    address2 = fields.Text(string='Address 2')
    mobile = fields.Char(string='Mobile', required=True)
    mobile2 = fields.Char(string='Mobile 2')
    area_id = fields.Many2one('customer.area', string='Area')
    area2_id = fields.Many2one('customer.area', string='Area 2')
    area_name = fields.Char('Area ', related='area_id.name', store=True)
    area2_name = fields.Char('Area 2', related='area2_id.name', store=True)
    note = fields.Text(string='Note')

    partner_id = fields.Many2one(
        'res.partner',
        string='Customer Account',
        help='Linked accounting partner for balance tracking'
    )

    @api.depends('customer_name', 'mobile')
    def _compute_display_name(self):
        for record in self:
            if record.customer_name and record.mobile:
                record.display_name = f"{record.customer_name} - {record.mobile}"
            elif record.customer_name:
                record.display_name = record.customer_name
            else:
                record.display_name = record.mobile or ''