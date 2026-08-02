from odoo import models, fields, api

class ProjectTask(models.Model):
    _inherit = 'project.task'

    show_display_in_project = fields.Boolean(compute='_compute_show_display_in_project', compute_sudo=True)

    # @api.depends('project_id')
    # def _compute_display_in_project(self):
    #     self.filtered(
    #         lambda t: not t.display_in_project and (
    #             not t.project_id or t.project_id != t.parent_id.project_id or t.parent_id
    #         )
    #     ).display_in_project = True

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('parent_id'):
                vals['display_in_project'] = True
        return super().create(vals_list)

