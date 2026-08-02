{
    'name': 'Sale Barcode Serial Scanner',
    'version': '18.0.1.0.0',
    'category': 'Sales',
    'summary': 'Rapidly scan serial numbers into sales order lines via camera/barcode scanner',
    'description': 'Adds a green Barcode Scanner button to sales orders for fast serial number entry.',
    'author': 'AI Studio Applet',
    'depends': ['sale_management', 'stock', 'barcodes'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/barcode_scan_wizard_view.xml',
        'wizard/serial_view_wizard_view.xml',
        'views/sale_order_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'sale_barcode_scanner/static/src/js/barcode_scanner_widget.js',
            'sale_barcode_scanner/static/src/xml/barcode_scanner_templates.xml',
            'https://cdn.jsdelivr.net/npm/html5-qrcode@2.3.8/html5-qrcode.min.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
