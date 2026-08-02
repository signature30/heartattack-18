from odoo import _, api, fields, models
import base64
import io

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class Inventory(models.Model):
    _inherit = "stock.inventory"

    def export_adjustment(self):
        field_names = [
            'inventory_display_name', 'product_id', 'location_id', 'prod_lot_id', 'theoretical_qty',
            'product_qty', 'difference_qty', 'product_uom_id', 'actual_cost_uom', 'total_diff_value']
        fields = self.env['stock.inventory.line'].fields_get()
        columns_headers = [fields.get(i).get('string') for i in field_names]
        export_data = self.line_ids.export_data(field_names).get('datas', [])
        if export_data:
            output = io.BytesIO()
            workbook = xlsxwriter.Workbook(output, {'in_memory': True})
            file_path = 'Stock Adjustment Report.xlsx'
            header_format = workbook.add_format({
                'bold': 1,
                'font_name': 'Aharoni',
                'border': 0,
                'font_size': 13,
                'align': 'center',
                'valign': 'vcenter',
                'font_color': 'black',
                'bg_color': '#c3c6c5',
            })
            worksheet = workbook.add_worksheet('Stock Adjustment')
            worksheet.set_column(0, 1, 35)
            worksheet.set_column(2, 8, 20)
            row = 0
            col = 0
            worksheet.write_row(row, col, columns_headers, header_format)
            total_diff = 0
            for line in export_data:
                row += 1
                total_diff += line[-1]
                worksheet.write_row(row, col, line)
            worksheet.merge_range(row + 1, 0, row + 1, 8, "Total Difference", header_format)
            worksheet.write(row + 1, 9, total_diff, header_format)

            workbook.close()
            output.seek(0)
            buff = base64.encodebytes(output.read())
            export_id = self.env['stock.inventory.export'].create(
                {'excel_file': buff, 'file_name': file_path})
            return {
                'type': 'ir.actions.act_url',
                'name': 'sales Report',
                'url': '/web/content/stock.inventory.export/%s/excel_file/%s?download=true' % (
                    export_id.id, file_path),
                'target': 'self'
            }
