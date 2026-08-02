""" Initialize Stock Inventory Export """

from odoo import _, api, fields, models


class StockInventoryExport(models.TransientModel):
    """
        Initialize Stock Inventory Export:
    """
    _name = 'stock.inventory.export'
    _description = 'Stock Inventory Export'

    excel_file = fields.Binary('Stock Inventory Excel Report', readonly=True)
    file_name = fields.Char('Excel File', size=64, readonly=True)
