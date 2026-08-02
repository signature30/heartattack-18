# -*- coding: utf-8 -*-
{
    'name': "Signature Growth Rate",
    'author': "",
    'website': "https://www.yourcompany.com",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['stock', 'rfq_creation'],
    "data": [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/growth_rate.xml',
        'views/product_product.xml',
        "wizard/pull_updated_products.xml",
        'wizard/mass_edit.xml',
        'views/menus.xml'
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
