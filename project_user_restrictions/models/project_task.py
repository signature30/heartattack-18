from odoo import models, fields, api

class ProjectTask(models.Model):
    _inherit = 'project.task'

    is_user_assigned_to_subtasks = fields.Boolean(
        compute='_compute_is_user_assigned_to_subtasks',
        store=False,
    )

    @api.depends('child_ids.user_ids')
    def _compute_is_user_assigned_to_subtasks(self):
        for task in self:
            if not task.child_ids:
                task.is_user_assigned_to_subtasks = True  # No subtasks, allow visibility
            else:
                task.is_user_assigned_to_subtasks = any(
                    self.env.user in subtask.user_ids for subtask in task.child_ids
                )