# -*- coding: utf-8 -*-
{
    'name': "POS Cash Opening Zero",
    'description': """POS Cash Opening Zero""",

    'author': "Signature",
    'website': "",
    'category': 'Other',
    'version': '18.0.0.1',

    'depends': ['point_of_sale'],

    'data': [

    ],
    'assets': {
        'point_of_sale._assets_pos': [
            "pos_cash_opening_zero/static/src/js/ClosePosPopup.js",
            # "pos_cash_opening_zero/static/src/js/pos_store.js",
            # "pos_cash_opening_zero/static/src/js/CashOpeningPopup.js",
            "pos_cash_opening_zero/static/src/js/opening_control_popup.js",
            "pos_cash_opening_zero/static/src/xml/opening_control_popup.xml",
            "pos_cash_opening_zero/static/src/xml/closing_popup.xml",
            "pos_cash_opening_zero/static/src/css/pos.css",
        ],
    },
    'license': 'LGPL-3',
    'application': True,
}
