from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ResUsers(models.Model):
    _inherit = 'res.users'




    scrap_notification = fields.Boolean(
        string='Scrap Notification'
    )
    
    