{
    'name': 'POS Password Protection',
    'version': '18.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Add password protection for critical POS operations',
    'description': """
        Point of Sale Password Protection
        ==================================

        This module adds password protection for critical POS operations:
        - Line Discount
        - Delete Order
        - Global Discount
        - Close Session
        - Change Sign (+/- button)
        - Price Change
        - Refund
        - Cash In/Out

        Each operation can be individually locked with a password requirement.
    """,
    'author': 'Signature',
    'website': 'https://www.signature.com',
    'depends': ['point_of_sale'],
    'data': [
        'security/ir.model.access.csv',
        'views/res_config_settings_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'signature_pos_password/static/src/app/popups/password_popup.js',
            'signature_pos_password/static/src/app/popups/password_popup.xml',
            'signature_pos_password/static/src/app/patches/pos_store_patch.js',
            'signature_pos_password/static/src/app/patches/product_screen_patch.js',
            'signature_pos_password/static/src/app/patches/order_summary_patch.js',
            'signature_pos_password/static/src/app/patches/ticket_screen_patch.js',
            'signature_pos_password/static/src/app/patches/control_buttons_patch.js',
        ],
    },
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
