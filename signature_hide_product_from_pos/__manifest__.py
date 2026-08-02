{
    'name': 'Signature Hide Product from POS',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Hide specific products from POS sessions',
    'description': """
        This module allows you to hide specific products from POS sessions.
        You can configure which products should be hidden for specific POS sessions.
    """,
    'author': 'Heart-Attack',
    'website': '',
    'depends': ['point_of_sale', 'product'],
    'data': [
        'security/ir.model.access.csv',
        'views/hide_product_pos_views.xml',
        'views/pos_session_views.xml',
        'views/pos_config_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'signature_hide_product_from_pos/static/src/js/**/*',
            'signature_hide_product_from_pos/static/src/app/**/*',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
