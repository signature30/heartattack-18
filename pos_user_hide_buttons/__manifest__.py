# -*- coding: utf-8 -*-
{
    'name': "POS User Hide Buttons",
    'description': """POS User Hide Buttons""",

    'author': "Signature",
    'website': "",
    'category': 'Other',
    'version': '18.0.0.1',

    'depends': ['point_of_sale', 'pos_discount', 'pos_hr'],

    'data': [
        "views/res_users.xml",
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            "pos_user_hide_buttons/static/src/xml/navbar.xml",
            "pos_user_hide_buttons/static/src/xml/control_buttons.xml",
        ],
    },
    'license': 'LGPL-3',
    'application': True,
}
