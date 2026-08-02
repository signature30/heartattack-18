# -*- coding: utf-8 -*-
{
    'name': "Project Task Notification",
    'summary': """Project Task Notification""",
    'description': """
        Project Task Notification
        ** Sends notifications to users when a task is created or updated.
        ** Allows configuration of notification settings per project.
    """,
    'author': "",
    'website': "https://www.yourcompany.com",
    'category': 'Uncategorized',
    'version': '0.1',

    'depends': ['project'],
    "data": [
        'data/ir_rule.xml',
        'data/cron_job.xml',
        'data/mail_activity_type.xml', 

        #'security/ir.model.access.csv',
        #'security/security.xml'
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}

