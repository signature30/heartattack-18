{
    'name': 'POS Zero Opening Balance',
    'version': '18.0',
    'category': 'Point of Sale',
    'summary': "POS Zero Opening Balance",
    'description': "POS Zero Opening Balance",
    'author': 'Signature',
    'company': 'Signature',
    'maintainer': 'Signature',
    'depends': ['point_of_sale'],
    'data': [
        'views/pos_config.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_zero_opening/static/src/js/OpeningControlPopup.js',
        ],
    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
