# -*- coding: utf-8 -*-
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "POS Analytic Account",
    "summary": "POS Analytic Account",
    "author": "Signature",
    "category": "Point Of Sale, Accounting",
    "version": "18.0.1.0.0",
    "license": "AGPL-3",
    "depends": ["point_of_sale","account","analytic","stock","stock_adjustment"],
    "data": [
        "security/ir.model.access.csv",
        "views/res_config_settings.xml",
        "views/account_account.xml",
        "views/stock_location.xml",
        "views/inventory_analytic_account.xml",
        "views/stock_adjustment.xml",
        "views/menu.xml"
    ],
}
