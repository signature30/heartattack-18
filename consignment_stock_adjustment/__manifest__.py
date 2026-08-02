# -*- coding: utf-8 -*-
{
    "name": "Consignment Stock Adjustment",
    "version": "18.0.1.0.0",
    "category": "Inventory",
    "summary": "Default the consignment vendor as owner when adjusting consigned products",
    "description": "Bridge module: when a stock adjustment is started, products whose "
                   "category has a consignment vendor set get that vendor as the "
                   "owner on the resulting quant.",
    "author": "Signature, Mohamed Zarroug",
    "depends": ["consignment_accounting_entry", "stock_adjustment"],
    "data": [],
    "installable": True,
    "auto_install": True,
    "application": False,
    "license": "LGPL-3",
}
