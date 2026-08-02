# -*- coding: utf-8 -*-
{
    'name': "Stock Adjustment Report",
    'summary': """ Stock Adjustment Report""",
    'author': "ITSS , Eslam Abdelmaaboud",
    'website': "http://www.itss-c.com",
    'category': 'Inventory',
    'version': '18.0.0.1',
    'depends': ['stock_adjustment'],
    'data': [
        'security/ir.model.access.csv',
        'views/stock_adjustment.xml',
        'wizard/stock_inventory_export.xml',
    ],
}
