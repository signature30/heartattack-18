{
    "name": "Search POS Cashier Name",
    "version": "18.0.1.0.0",
    "category": "Point of Sale",
    "summary": "Add searchable cashier selection popup on POS login",
    "depends": [
        "point_of_sale"
    ],
    "data": [],
    "assets": {
        "point_of_sale._assets_pos": [
            "search_pos_cashier_name/static/src/app/popups/cashier_selection_popup.js",
            "search_pos_cashier_name/static/src/app/popups/cashier_selection_popup.xml",
            "search_pos_cashier_name/static/src/app/overrides/login_screen.js",
            "search_pos_cashier_name/static/src/app/overrides/cashier_name.js",
            "search_pos_cashier_name/static/src/app/overrides/cashier_name.xml",
            "search_pos_cashier_name/static/src/app/overrides/selection_popup.js",
            "search_pos_cashier_name/static/src/app/overrides/selection_popup.xml"
        ]
    },
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3"
}
