# -*- coding: utf-8 -*-
#############################################################################
#
#    Copyright (C) 2024 Digital Integrated Transformation Solutions (<https://www.digitscode.com>)
#    All Rights Reserved
#
#############################################################################

{
    'name': 'Internal Transfer Management',
    'version': '18.0.1.7',
    'category': 'Accounting/Payment',
    'summary': """Advanced internal transfer management system with multi-step approvals 
               and automated reconciliation""",
    'description': """
Cash Management System
=====================
A comprehensive cash management solution designed for modern businesses.

Key Features
-----------
* Internal Transfers
    - Smart inter-account transfers
    - Automated balance validation
    - Real-time balance checking
    - Multi-step approval process
    - Automatic reconciliation
    - Transfer tracking and history

* Bank Management
    - Bank account management
    - Real-time balance monitoring
    - Transaction validation
    - Multi-currency support
    - Statement reconciliation

* Security & Control
    - Multi-level approvals
    - Audit trails
    - Access control
    - Transaction limits
    - Validation rules

Technical Features
----------------
* Advanced balance validation
* Real-time transaction processing
* Automated sequence generation
* Smart date handling
* Enhanced error handling
* Performance optimized queries
""",
    'author': 'Digital Integrated Transformation Solutions (DigitsCode)',
    'website': 'https://www.digitscode.com',
    'depends': [
        'base',
        'account',
        'web',
        'mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'views/internal_transfer_views.xml',
        'views/account_bank_statement_views.xml',
        'views/res_config_settings_view.xml',
        'data/sequence.xml',
    ],
    'images': [
        'static/description/banner.png',
    ],
    'license': 'OPL-1',
    'installable': True,
    'application': False,
    'auto_install': False,
    'sequence': 1,
    'price': 5,
    'currency': 'usd',
}
