from odoo import models, fields, api, _
from odoo.exceptions import UserError

class ProjectTask(models.Model):
    _inherit = 'project.task'



    have_deadline_mail = fields.Boolean()
    have_start_deadline_mail = fields.Boolean()
    
    display_in_project = fields.Boolean(
        #compute='_compute_display_in_project', 
        store=True, 
        readonly=False,
        export_string_translation=False,
        default=True,
    )

    


    def create_deadline_notifications(self):
        today = fields.Date.today()
        activity = self.env['mail.activity']
        tasks = self.search([
            ('date_deadline', '!=', False),
            ('stage_id', '!=', 'done'),
            ('user_ids', '!=', False),
            ('have_deadline_mail', '=', False)
        ])

        for task in tasks:
            if task.date_deadline.date() < today and not task.have_deadline_mail:
                user_ids = task.user_ids | task.project_id.user_id
                for user in user_ids:
                    values = {
                        'res_model': 'project.task',
                        'res_model_id': self.env.ref('project.model_project_task').id,
                        'res_id': task.id,
                        'activity_type_id': self.env.ref('project_task_notification.exceeded_deadline_activity').id,
                        'user_id': user.id,
                        'summary': _('The deadline for the task "{}" in the project "{}" has been exceeded').format(task.name , task.project_id.name),
                        
                    }
                    activity.create(values)
                    task.have_deadline_mail = True

    


    def create_mail_activity(self, record):
        activity = self.env['mail.activity']
        for rec in record:
            if rec.date_deadline and not rec.have_start_deadline_mail:
                for user in rec.user_ids:
                    values = {
                        'res_model': 'project.task',
                        'res_model_id': self.env.ref('project.model_project_task').id,
                        'res_id': rec.id,
                        'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                        'user_id': user.id,
                        'summary': _(' "{}" is The deadline for the task "{}" in the project "{}" ').format(rec.date_deadline.date(), rec.name , rec.project_id.name),
                    }
                    activity.create(values)
                    rec.have_start_deadline_mail = True

    def create(self,vals):
        """Override create method to add custom logic."""
        tasks = super(ProjectTask, self).create(vals)
        # create user activity for the task
        #tasks.create_mail_activity()
        return tasks