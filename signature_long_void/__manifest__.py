{
    'name': 'POS Long Void - Scrap Picking with User Choice',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Create scrap pickings for POS refunds with user choice',
    'description': """
        POS Long Void Module
        ====================

        This module adds long void functionality to Point of Sale refunds:

        * Enable Long Void in POS Configuration
        * Configure a Long Void Operation Type for scrap pickings
        * When processing refunds, users can choose between:
          - Short Void: Normal refund (items returned to stock)
          - Long Void: Refund + scrap items (creates additional scrap picking)
        * Works with both real-time and session-closing inventory management
        * Popup interface for easy void type selection
    """,
    'author': 'Signature',
    'website': 'https://www.signature.com',
    'depends': [
        'point_of_sale',
        'stock',
    ],
    'data': [
        'views/pos_config_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'signature_long_void/static/src/app/popups/void_type_popup.js',
            'signature_long_void/static/src/app/popups/void_type_popup.xml',
            'signature_long_void/static/src/app/models/pos_order.js',
            'signature_long_void/static/src/app/overrides/ticket_screen.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
