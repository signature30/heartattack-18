{
    'name': 'POS Product Components Information',
    'version': '18.0',
    'category': 'Point of Sale',
    'summary': "Add product components description.",
    'description': "This app easily allows us to add product components information on product from and display it in pos screen.",
    'author': 'Signature, Mohamed Zarroug',
    'company': 'Signature',
    'maintainer': 'Signature',
    'depends': ['point_of_sale'],
    'data': [
        'views/product_product_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_product_components_info/static/src/component/*.scss',
            'pos_product_components_info/static/src/component/*.xml',
            'pos_product_components_info/static/src/component/*.js',
        ],
    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
