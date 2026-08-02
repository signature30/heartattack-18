from odoo import models, fields, _
from collections import defaultdict


class PosSessionEmployeeXlsx(models.AbstractModel):
    _name = 'report.pos_session_by_cashier_report.pos_session_employee_xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'POS Session Orders by Employee (XLSX)'

    def generate_xlsx_report(self, workbook, data, sessions):
        self = self.with_context(lang=self.env.user.lang)
        bold = workbook.add_format({'bold': True, 'align': 'center', 'valign':'vcenter'})
        header = workbook.add_format({'bold': True,'align': 'center', 'valign':'vcenter'})
        cell = workbook.add_format({'align': 'center', 'valign':'vcenter'})
        cell_money = workbook.add_format({'num_format': '#,##0.00','align': 'center', 'valign':'vcenter'})
        bold_money = workbook.add_format({'bold': True,'num_format': '#,##0.00','align': 'center', 'valign':'vcenter'})
        for session in sessions:
            sheet = workbook.add_worksheet(session.name[:31])
            current_time = fields.Datetime.context_timestamp(self, fields.Datetime.now()).strftime('%Y-%m-%d %H:%M')
            sheet.merge_range(0, 0, 1, 1, _('Date: %s', current_time), bold)
            sheet.merge_range(0, 2, 1, 3, _('Session No: %s', session.name), bold)
            sheet.merge_range(0, 4, 1, 10, _('POS Session Employee Sales Report'), bold)
            row = 2
            is_rtl = self.env.user.lang.startswith('ar')
            if is_rtl:
                sheet.right_to_left()
            headers = [
                _('Employee'),
                _('Orders'),
                _('Refunded'),
                _('Total Sales Amount'),
                _('Total Refunded Amount'),
                _('Gross Sales'),
                _('Cash'),
                _('Visa'),
                _('Expenses'),
                _('Net Sales'),
                _('Net Cash'),
            ]
            for col, h in enumerate(headers):
                sheet.write(row, col, h, header)
                sheet.set_column(col, col, 18)
            row += 1
            orders = self.env['pos.order'].search([
                ('session_id', '=', session.id),
                ('state', 'in', ['paid', 'done', 'invoiced']),
            ])
            if not orders:
                sheet.merge_range(2, 0, 3, 8, _('No Orders have been made yet on this session'), bold)
            else:
                employees = orders.mapped('employee_id')
                total_orders = 0
                total_refunds = 0
                total_sale_sum = 0.0
                total_refund_sum = 0.0
                total_gross_sales = 0.0
                total_cash = 0.0
                total_visa = 0.0
                total_operation_cost = 0.0
                total_net_sales = 0.0
                total_net_cash = 0.0
                for employee in employees:
                    employee_orders = orders.filtered(lambda o: o.employee_id == employee)
                    completed_orders = employee_orders.filtered(lambda o: not o.refunded_order_id)
                    refunded_orders = employee_orders.filtered(lambda o: o.refunded_order_id)
                    order_count = len(completed_orders)
                    refund_count = len(refunded_orders)
                    total_sale = sum(o.amount_total for o in completed_orders)
                    total_refund = sum(abs(o.amount_total) for o in refunded_orders)
                    gross_cash_amount =  sum(p.amount for p in completed_orders.payment_ids.filtered(lambda p: p.payment_method_id.payment_method_type == 'cash')) - total_refund
                    visa_amount =  sum(p.amount for p in completed_orders.payment_ids.filtered(lambda p: p.payment_method_id.payment_method_type == 'visa'))
                    operation_cost = sum(self.env['account.move'].search([('employee_id','=',employee.id),('pos_session_ids','in',orders.session_id.id)]).line_ids.mapped('credit'))                    
                    sheet.write(row, 0, employee.name, cell)
                    sheet.write(row, 1, order_count, cell)
                    sheet.write(row, 2, refund_count, cell)
                    sheet.write(row, 3, total_sale, cell_money)
                    sheet.write(row, 4, total_refund, cell_money)
                    sheet.write(row, 5, total_sale - total_refund, cell_money) # Groos Sales
                    sheet.write(row, 6, gross_cash_amount, cell_money)
                    sheet.write(row, 7, visa_amount, cell_money)
                    sheet.write(row, 8, operation_cost, cell_money)
                    sheet.write(row, 9, total_sale - total_refund - operation_cost, cell_money) # Net Sales
                    sheet.write(row, 10, gross_cash_amount - operation_cost, cell_money)
                    total_orders += order_count
                    total_refunds += refund_count
                    total_sale_sum += total_sale
                    total_refund_sum += total_refund
                    total_gross_sales += (total_sale - total_refund)
                    total_cash += gross_cash_amount
                    total_visa += visa_amount
                    total_operation_cost += operation_cost
                    total_net_sales += (total_sale - total_refund - operation_cost)
                    total_net_cash += (gross_cash_amount - operation_cost)
                    row += 1
                row += 1
                sheet.write(row, 0, _('Total'), bold)
                sheet.write(row, 1, total_orders, bold)
                sheet.write(row, 2, total_refunds, bold)
                sheet.write(row, 3, total_sale_sum, bold_money)
                sheet.write(row, 4, total_refund_sum, bold_money)
                sheet.write(row, 5, total_gross_sales, bold_money)
                sheet.write(row, 6, total_cash, bold_money)
                sheet.write(row, 7, total_visa, bold_money)
                sheet.write(row, 8, total_operation_cost, bold_money)
                sheet.write(row, 9, total_net_sales, bold_money)
                sheet.write(row, 10, total_net_cash, bold_money)
