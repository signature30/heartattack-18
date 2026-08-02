{
    'name': 'Stock Barcode Serial Scanner',
    'version': '18.0.1.0.0',
    'category': 'Inventory',
    'summary': 'Scan/select/import serial numbers into stock pickings via barcode scanner',
    'author': 'AI Studio Applet',
    'depends': ['stock', 'sale_barcode_scanner'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/barcode_scan_wizard_view.xml',
        'views/stock_picking_type_views.xml',
        'views/stock_picking_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
