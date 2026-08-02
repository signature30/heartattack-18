# -*- coding: utf-8 -*-
{
    "name": "Batch MOs",
    "version": "18.0",
    "category": "Manufacturing",
    "summary": "Create MOs in Batches",
    "description": "This feature will allow user to create multiple MOs from one wizard.",
    "author": 'Signature, Mohamed Zarroug',
    "depends": ["base","mrp"],
    "data": [
        "data/sequence.xml",
        "security/ir.model.access.csv",
        "views/batch_mo_views.xml",
        "views/mrp_views.xml"
    ],
    "assets": {},
    "license": "LGPL-3",
    "installable": True,
    "auto_install": False,
    "application": True
}