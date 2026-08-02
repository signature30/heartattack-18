# -*- coding: utf-8 -*-
{
    'name': 'POS Branch Management',
    'version': '1.0.9',
    'category': 'Point of Sale',
    'summary': 'Manage POS by Branches',
    'description': """
        This module adds branch management to Point of Sale:
        - Define branches for your organization
        - Assign branches to POS configurations
        - Track orders by branch with daily and regular tracking numbers
        - Search orders by tracking numbers
        - Branch analysis in POS reports
    """,
    'depends': ['point_of_sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/pos_branch_views.xml',
        'views/pos_config_views.xml',
        'views/pos_order_views.xml',
        'views/pos_report_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'signature_pos_branch/static/src/css/ticket_screen.css',
            'signature_pos_branch/static/src/app/store/pos_store.js',
            'signature_pos_branch/static/src/app/models/pos_order.js',
            'signature_pos_branch/static/src/app/screens/ticket_screen/ticket_screen.js',
            'signature_pos_branch/static/src/app/screens/ticket_screen/ticket_screen.xml',
            'signature_pos_branch/static/src/app/screens/receipt_screen/receipt/order_receipt.xml',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
}
