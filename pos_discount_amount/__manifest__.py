{
    'name': 'POS Discount amount',
    'version': '18.0',
    'category': 'Point of Sale',
    'summary': "Add amount discounts.",
    'description': "This app easily allows us to add amount discounts.",
    'author': 'Signature, Mohamed Zarroug',
    'company': 'Signature',
    'maintainer': 'Signature',
    'depends': ['pos_discount'],
    'data': [
        # 'views/pos_views.xml',
        # 'views/loyalty_program_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_discount_amount/static/src/xml/*.xml',
            'pos_discount_amount/static/src/css/*.css',
            'pos_discount_amount/static/src/js/*.js',
        ],
    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
