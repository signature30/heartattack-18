# -*- coding: utf-8 -*-
{
    'name': "POS Print Receipt Many Times",
    'summary': "Allow printing the POS receipt multiple times per order",
    'author': "Mahmoud Naguib",
    'website': '',
    'category': 'Point of Sale',
    'version': '18.0.1.0.0',
    'license': 'LGPL-3',

    'depends': ['point_of_sale'],

    'data': [
        'views/res_config_settings.xml',
    ],

    'assets': {
        'point_of_sale._assets_pos': [
            'pos_print_many_receipts/static/src/js/ManyReceiptScreen.js',
        ],
    },
    'application':True,
    "installable": True,
}
