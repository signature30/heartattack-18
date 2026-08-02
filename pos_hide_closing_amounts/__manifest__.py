{
    'name': 'POS Hide Closing Details',
    'version': '18.0',
    'category': 'Point of Sale',
    'summary': "POS Hide Closing Details",
    'description': "POS Hide Closing Details",
    'author': 'Signature',
    'company': 'Signature',
    'maintainer': 'Signature',
    'depends': ['point_of_sale', 'pos_hr'],
    'data': [
        'security/security.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            # 'pos_hide_closing_amounts/static/src/js/',
            'pos_hide_closing_amounts/static/src/css/pos.css',
            'pos_hide_closing_amounts/static/src/xml/closePosPopup.xml',
        ],
    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
