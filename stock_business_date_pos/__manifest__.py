# -*- coding: utf-8 -*-
{
    'name': "Stock Business Date - Point of Sale",
    'summary': """ Stock Business Date from Point of Sale Session Openning Date """,
    'author': "Signature, Mohamed Zarroug",
    'category': 'Inventory',
    'version': '18.0.0.1.0',
    'depends': ['stock_business_date','point_of_sale'],
    'data': [
        'views/pos_order_views.xml',
        'views/pos_payment_views.xml'
    ],
}
