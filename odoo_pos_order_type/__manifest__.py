# -*- coding: utf-8 -*-
#################################################################################
# Author      : CFIS (<https://www.cfis.store/>)
# Copyright(c): 2017-Present CFIS.
# All Rights Reserved.
#
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# If not, see <https://www.cfis.store/>
#################################################################################

{
    "name": "POS Order Type | POS Order Types | Order Type in POS",
    "summary": """
        This module will help the odoo pos users to add order on order from pos screen.
    """,
    "version": "18.1",
    "description": """
        This module will help the odoo pos users to add order on order from pos screen.
    """,    
    "author": "CFIS",
    "maintainer": "CFIS",
    "license" :  "Other proprietary",
    "website": "https://www.cfis.store",
    "images": ["images/odoo_pos_order_type.png"],
    "category": "Point of Sale",
    "depends": [
        "base",
        "point_of_sale",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/pos_order_type_views.xml",
        "views/pos_order_views.xml",
        "views/pos_config_setting_views.xml",
        'views/pos_config_views.xml'
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "/odoo_pos_order_type/static/src/js/*.*",
        ],        
    },
    "installable": True,
    "application": True,
    "price"                 :  8.00,
    "currency"              :  "EUR",
    "pre_init_hook"         :  "pre_init_check",
}
