# -*- coding: utf-8 -*-
{
    'name': "Stock Adjustment",
    'summary': """ Stock Adjustment """,
    'author': "ITSS , Eslam Abdelmaaboud",
    'website': "http://www.itss-c.com",
    'category': 'Inventory',
    'version': '18.0.0.1.0',
    'depends': ['stock', 'stock_account', 'mrp'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/stock_adjustment.xml',
        'views/stock_quant.xml',
        'views/product_template.xml',
        'report/stock_adjustment.xml',
        'data/mail_activity.xml',
    ],
}
