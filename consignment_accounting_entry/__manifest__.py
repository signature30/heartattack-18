# -*- coding: utf-8 -*-
{
    "name": "Consignment Accounting",
    "version": "18.0",
    "category": "Accounting",
    "summary": "Reconcile Consigment Entries",
    "description": "This feature will allow user to automatically create an journal entry for consigment products.",
    "author": 'Signature, Mohamed Zarroug',
    "depends": ["base","account"],
    "data": [
        "views/res_config_settings_views.xml",
        "views/account_views.xml",
        "views/product_category_views.xml",
        "views/account_move_views.xml",
        "views/stock_views.xml",
        "views/res_partner_views.xml",
    ],
    "assets": {},
    "license": "LGPL-3",
    "installable": True,
    "auto_install": False,
    "application": True
}