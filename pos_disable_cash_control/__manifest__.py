# -*- coding: utf-8 -*-
{
    'name': "POS Disable Cash Control",
    'description': """POS Disable Cash Control""",

    'author': "Signature",
    'website': "",
    'category': 'Other',
    'version': '18.0.0.1',

    'depends': ['point_of_sale'],

    'data': [
        'views/res_config_settings.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            # 'pos_disable_cash_control/static/src/js/Chrome.js',
            # 'pos_disable_cash_control/static/src/js/HeaderButton.js',
            # "pos_disable_cash_control/static/src/js/ClosePosPopup.js",
            "pos_disable_cash_control/static/src/js/pos_store.js",
            # "pos_disable_cash_control/static/src/js/CashOpeningPopup.js",
        ],
    },
    'license': 'LGPL-3',
    'application': True,
}
