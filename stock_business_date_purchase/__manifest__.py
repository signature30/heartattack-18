# -*- coding: utf-8 -*-
{
    'name': "Stock Business Date - Purchase",
    'summary': """ Stock Business Date from Purchase Order (Backdate affect available) """,
    'author': "Signature, Mohamed Zarroug",
    'category': 'Inventory',
    'version': '18.0.0.1.0',
    'depends': ['purchase_stock','stock_business_date'],
    'data': [
        'views/purchase_views.xml'
    ],
}
