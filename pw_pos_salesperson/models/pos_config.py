# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.exceptions import AccessError
import logging
_logger = logging.getLogger(__name__)

class PosConfig(models.Model):
    _inherit = 'pos.config'

    allow_salesperson = fields.Boolean('Allow Salesperson')
    sale_person_ids = fields.Many2many("hr.employee",)
    sale_users_ids = fields.Many2many("res.users", string="Salesperson Users",)


    def get_sale_person_by_id(self, sale_person_id):
        if self.allow_salesperson and self.sale_users_ids and sale_person_id:
            users = self.env['res.users'].search_read(
                [('id', '=', sale_person_id)], ['id', 'name'])
            sales_persons_by_id = {user['id']: {'id': user['id'], 'name': user['name']} for user in users}
            return sales_persons_by_id
        else:
            return dict()

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    allow_salesperson = fields.Boolean(related='pos_config_id.allow_salesperson',readonly=False)
    sale_person_ids = fields.Many2many(related="pos_config_id.sale_person_ids",readonly=False)
    sale_users_ids = fields.Many2many(related="pos_config_id.sale_users_ids",readonly=False)


class PosSession(models.Model):
    _inherit = 'pos.session'

    sale_person_ids = fields.Many2many(related="config_id.sale_person_ids", readonly=False)
   
    # @api.model
    # def _load_pos_data(self, data):
    #     result = super()._load_pos_data(data)
    #     config = self.env['pos.config'].browse(self.config_id.id)

    #     if config:
    #         # Ensure sale_users_ids are formatted for JS            
    #         result['data'][0]['_sale_person_ids'] = [{'id': u.id, 'name': u.name, 'image_url': '/web/image/res.users/%s/avatar_128' % u.id} for u in config.sale_person_ids]
    #     return result


    @api.model
    def _load_pos_data(self, data):
        result = super()._load_pos_data(data)
        config = self.env['pos.config'].browse(self.config_id.id)

        if config:
            # sudo() is required here because sale_person_ids may contain employees
            # from other companies (e.g. cross-company salesperson setup).  The
            # "Employee multi company rule" would otherwise deny access to those
            # records based on the currently active company context, even when the
            # target company is in the user's allowed-companies list.
            sale_persons = config.sale_person_ids.sudo()

            result['data'][0]['_sale_person_ids'] = [
                emp for emp in sale_persons
            ]

            result['sales_persons_by_id'] = {
                emp.id: emp for emp in sale_persons
            }

        return result