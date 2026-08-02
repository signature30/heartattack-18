# -*- coding: utf-8 -*-
{
    'name': "Signature Task Notification",
    'summary': "Signature Task Notification",
    'description': """Signature Task Notification
    """,
    'author': "Signature",
    'category': 'Project',
    'version': '18.0',
    'license': 'LGPL-3',
    'depends': ['project', 'project_todo'],
    'data': [
        'data/activity_data.xml',
        'data/cron_jobs.xml',
    ],
    'installable': True,
    'auto_install': False,
}
