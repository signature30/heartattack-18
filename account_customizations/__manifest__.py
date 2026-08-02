# -*- coding: utf-8 -*-
{
    'name': "Account Customization",
    'summary': """Account Customization
    """,
    'author': "Mahmoud Naguib",
    "version": "18.0.1.0.0",
    "category": "Accounting",
    "depends": ["account"],
    "data": [
        'security/security.xml',
        # 'security/ir.model.access.csv',
        'views/res_users.xml',
        #'views/account_journal.xml',
        'views/account_journal_dashboard_view.xml',
    ],
    "license": 'AGPL-3',
    'installable': True,
}
