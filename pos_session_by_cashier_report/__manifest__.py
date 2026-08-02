# -*- coding: utf-8 -*-

{
    'name': 'Cash Report by Employees',
    'category': 'Point of Sales',
    'author': 'Signature, Mohamed Zarroug',
    'summary': 'POS Session Cash report by employee',
    'depends': ['point_of_sale', 'report_xlsx'],
    'data': [
        'report/report_standard_report.xml',
        'views/pos_session_views.xml',
        'views/account_move_views.xml'
    ],
    'demo': [],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_session_by_cashier_report/static/src/js/*.js',
        ],
    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,

}
