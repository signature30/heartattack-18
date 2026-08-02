from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ProjectProject(models.Model):
    _inherit = 'project.project'

    
    allow_user_ids = fields.Many2many(
        comodel_name='res.users',
        string='Allow User',
        help='Users who can view this project. If empty, all users can view the project.',
    )