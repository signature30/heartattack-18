{
    "name": "Gate Kitchen & Prep Printing",
    "version": "18.0.1.0.0",
    "category": "Point of Sale",
    "summary": "Kitchen & Prep auto-printing for POS using a Print API + CUPS queues",
    "depends": ["point_of_sale", "product", "base", "signature_call_center"],
    "data": [
        "security/ir.model.access.csv",

        # settings first is fine either way
        "views/res_company_views.xml",

        # actions are defined inside these files, so load them BEFORE menu.xml
        "views/printer_views.xml",
        "views/rule_views.xml",
        "views/pos_orders_views.xml",
        "views/pos_config_views.xml",
        # menu last (references actions)
        "views/menu.xml",

        "report/kitchen_ticket.xml",
        "report/kitchen_ticket_templates.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "gate_kitchen_print/static/src/js/hall_preparation_print.js",
        ],
    },
    "installable": True,
    "application": False,
    "license": "LGPL-3",
}
