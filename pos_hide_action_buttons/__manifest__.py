# -*- coding: utf-8 -*-
{
    'name': "POS Hide Action Buttons",
    'description': """POS Hide Action Buttons""",

    'author': "Signature",
    'website': "",
    'category': 'Point of Sale',
    'version': '18.0.0.1',

    'depends': ['point_of_sale','pos_user_hide_buttons','pos_sale','pos_loyalty','pos_restaurant','pos_discount','odoo_pos_order_type'],

    'data': [
        "views/pos_config_views.xml",
        "views/hr_employee_views.xml",
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            "pos_hide_action_buttons/static/src/js/RecieveOrdersButton.js",
            "pos_hide_action_buttons/static/src/xml/control_buttons.xml",
        ],
    },
    'license': 'LGPL-3',
    'application': True,
}
