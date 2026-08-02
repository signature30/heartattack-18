from odoo import models, fields, api, _
from datetime import datetime, timedelta
from odoo.exceptions import ValidationError


class TaskDeadlineNotifier(models.Model):
    _inherit = 'project.task'

    is_deadline_notified = fields.Boolean()

    def send_deadline_activity_to_user(self, user):
        # activity_type = self.env.ref('signature_task_notification.activity_exceeded_deadline_notification')
        if self.date_deadline:
            activity_type = self.env.ref('mail.mail_activity_data_todo')
            self.env['mail.activity'].sudo().create({
                "activity_type_id": activity_type.id,
                "date_deadline": self.date_deadline,
                "res_id": self.id,
                "res_model_id": self.env.ref('project.model_project_task').id,
                "user_id": user.id,
                'summary': _("%s is the deadline for the task '%s' in the project '%s'") % (self.date_deadline.strftime("%d/%m/%Y"), self.name, self.project_id.name)
            })

    def send_exceeded_deadline_activity_to_user(self, user):
        activity_type = self.env.ref('signature_task_notification.activity_exceeded_deadline_notification')
        self.env['mail.activity'].sudo().create({
            "activity_type_id": activity_type.id,
            "date_deadline": self.date_deadline,
            "res_id": self.id,
            "res_model_id": self.env.ref('project.model_project_task').id,
            "user_id": user.id,
            'summary': _("The deadline for the task '%s' in the project '%s' has been exceeded") % (self.name, self.project_id.name)
        })

    def send_deadline_to_assignees(self):
        self.ensure_one()
        for user in self.user_ids:
            self.send_deadline_activity_to_user(user)

    def send_exceeded_deadline_to_assignees_project_manager(self):
        self.ensure_one()
        self.is_deadline_notified = True
        users = self.user_ids | self.project_id.user_id
        for user in users:
            self.send_exceeded_deadline_activity_to_user(user)

    @api.model
    def _get_deadline_exceeded_tasks(self):
        tasks = self.search([
            ('date_deadline', '<', fields.Date.today()),
            ('is_deadline_notified', '=', False),
            ('state', 'not in', ['1_done', '1_canceled']),
        ])
        for task in tasks:
            task.send_exceeded_deadline_to_assignees_project_manager()

    @api.model_create_multi
    def create(self, vals_list):
        tasks = super().create(vals_list)
        for task in tasks:
            if task.date_deadline:
                task.send_deadline_to_assignees()
        return tasks

    def write(self, vals):
        if vals.get('date_deadline'):
            vals['is_deadline_notified'] = False
        super().write(vals)
        if 'user_ids' in vals or 'date_deadline' in vals:
            for task in self:
                task.send_deadline_to_assignees()


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    def _action_done(self, feedback=False, attachment_ids=False):
        activity_type = self.env.ref('signature_task_notification.activity_exceeded_deadline_notification')
        task_model = self.env.ref('project.model_project_task')
        for activity in self.filtered(lambda a: a.activity_type_id == activity_type):
            if activity.user_id != self.env.user:
                raise ValidationError(_('You can not done this activity'))
        for activity in self.filtered(lambda a: a.res_model_id == task_model):
            if activity.user_id != self.env.user:
                raise ValidationError(_('You can not done this activity'))
        return super(MailActivity, self)._action_done(feedback, attachment_ids)

    def write(self, vals):
        task_model = self.env.ref('project.model_project_task')
        for activity in self:
            if activity.res_model_id == task_model and activity.user_id != self.env.user:
                raise ValidationError(_('You can not edit this activity'))
        super().write(vals)

    def unlink(self):
        task_model = self.env.ref('project.model_project_task')
        for activity in self:
            if activity.res_model_id == task_model and activity.user_id != self.env.user:
                raise ValidationError(_('You can not delete this activity'))
        super().unlink()

