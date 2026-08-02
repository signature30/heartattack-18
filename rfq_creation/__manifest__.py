# -*- coding: utf-8 -*-
{
    'name': "RFQ Creation",
    'summary': "RFQ Creation",
    'author': "My Company",
    'website': "https://www.yourcompany.com",
    'category': 'Uncategorized',
    'version': '0.1',

    'depends': ['stock_adjustment','purchase'],

    'data': [
        'data/ir_sequence.xml',
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/stock_inventory_views.xml',
        'views/res_users_views.xml',
        'wizard/create_rfq_wizard.xml'
    ],
}
