# -*- coding: utf-8 -*-
{
    'name': 'POS Salesperson',
    'version': '18.0.1.0',
    'author': 'Preway IT Solutions',
    'category': 'Point of Sale',
    'depends': ['point_of_sale', 'hr'],
    'summary': 'Assign salesperson on POS orderline from POS interface',
    'description': """
- Odoo POS Orderline user
- Odoo POS Orderline salesperson
- Odoo POS Salesperson
- Odoo POS Item Salesperson
- Odoo POS Item User
- Odoo POS product salesperson
    """,
    'data': [
        'views/pos_config_view.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            #'pw_pos_salesperson/static/src/js/OrderlinePatch.js',
            'pw_pos_salesperson/static/src/js/PosOrderline.js',
            'pw_pos_salesperson/static/src/js/Orderline.js',
            'pw_pos_salesperson/static/src/js/SalespersonButton.js',
            'pw_pos_salesperson/static/src/xml/pos.xml',
        ],
    },
    'installable': True,
    'application': True,
    "license": "LGPL-3",
}
