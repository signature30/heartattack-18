{
    'name': 'POS Cash in/ Cash out reasons',
    'version': '18.0',
    'category': 'Point of Sale',
    'summary': "Add reason for cash in / cash out.",
    'description': "This app easily allows us to add reasons to cash in / cash out with reson models.",
    'author': 'Signature, Mohamed Zarroug',
    'company': 'Signature',
    'maintainer': 'Signature',
    'depends': ['point_of_sale','accountant'],
    'data': [
        'security/ir.model.access.csv',
        'views/pos_cash_reason_views.xml',
    ],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_cash_reasons/static/src/xml/cash_move_popup.xml',
            'pos_cash_reasons/static/src/js/cash_move_popup.js',
        ],
    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': False,
}
