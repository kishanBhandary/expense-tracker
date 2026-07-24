import io
import csv
from datetime import datetime, timedelta, date
import calendar

from flask import render_template, redirect, url_for, flash, request, make_response, Response
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.reports import reports
from app.models import Income, Expense, Category

# Helper to compute date range from parameters
def get_report_range(report_type, date_str=None, month=None, year=None, start_date_str=None, end_date_str=None):
    today = datetime.utcnow().date()
    
    if report_type == 'daily':
        if date_str:
            try:
                dt = datetime.strptime(date_str, '%Y-%m-%d').date()
                return dt, dt, f"Daily Report for {dt.strftime('%d %b %Y')}"
            except ValueError:
                pass
        return today, today, f"Daily Report for {today.strftime('%d %b %Y')}"
        
    elif report_type == 'weekly':
        if date_str:
            try:
                dt = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                dt = today
        else:
            dt = today
        start_date = dt - timedelta(days=dt.weekday())
        end_date = start_date + timedelta(days=6)
        return start_date, end_date, f"Weekly Report ({start_date.strftime('%d %b')} to {end_date.strftime('%d %b %Y')})"
        
    elif report_type == 'monthly':
        try:
            m = int(month) if month else today.month
            y = int(year) if year else today.year
        except ValueError:
            m, y = today.month, today.year
            
        last_day = calendar.monthrange(y, m)[1]
        start_date = date(y, m, 1)
        end_date = date(y, m, last_day)
        month_name = calendar.month_name[m]
        return start_date, end_date, f"Monthly Report - {month_name} {y}"
        
    elif report_type == 'yearly':
        try:
            y = int(year) if year else today.year
        except ValueError:
            y = today.year
        start_date = date(y, 1, 1)
        end_date = date(y, 12, 31)
        return start_date, end_date, f"Yearly Report - {y}"
        
    elif report_type == 'custom':
        start_date = today - timedelta(days=30)
        end_date = today
        if start_date_str:
            try:
                start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        if end_date_str:
            try:
                end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        return start_date, end_date, f"Custom Report ({start_date.strftime('%d %b %Y')} to {end_date.strftime('%d %b %Y')})"
        
    # Default to Monthly
    last_day = calendar.monthrange(today.year, today.month)[1]
    return date(today.year, today.month, 1), date(today.year, today.month, last_day), f"Monthly Report - {calendar.month_name[today.month]} {today.year}"

# Core data loader
def load_report_data(start_date, end_date):
    incomes = Income.query.filter(
        Income.user_id == current_user.id,
        Income.date >= start_date,
        Income.date <= end_date
    ).order_by(Income.date.asc()).all()
    
    expenses = Expense.query.filter(
        Expense.user_id == current_user.id,
        Expense.date >= start_date,
        Expense.date <= end_date
    ).order_by(Expense.date.asc()).all()
    
    total_income = sum(inc.amount for inc in incomes)
    total_expense = sum(exp.amount for exp in expenses)
    balance = total_income - total_expense
    
    # Category Breakdown
    cat_breakdown = {}
    for exp in expenses:
        cat_name = exp.category.name if exp.category else 'Other'
        cat_color = exp.category.color if exp.category else '#95a5a6'
        if cat_name not in cat_breakdown:
            cat_breakdown[cat_name] = {'amount': 0.0, 'color': cat_color}
        cat_breakdown[cat_name]['amount'] += exp.amount
        
    for name, details in cat_breakdown.items():
        details['percentage'] = round((details['amount'] / total_expense) * 100, 1) if total_expense > 0 else 0.0
        
    return incomes, expenses, total_income, total_expense, balance, cat_breakdown

@reports.route('/')
@login_required
def view_report():
    report_type = request.args.get('type', 'monthly')
    date_str = request.args.get('date', '')
    month = request.args.get('month', '', type=str)
    year = request.args.get('year', '', type=str)
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    
    start_date, end_date, title = get_report_range(report_type, date_str, month, year, start_date_str, end_date_str)
    incomes, expenses, total_income, total_expense, balance, cat_breakdown = load_report_data(start_date, end_date)
    
    today = datetime.utcnow()
    
    return render_template(
        'reports/view.html',
        title='Financial Reports',
        report_title=title,
        report_type=report_type,
        start_date=start_date.strftime('%Y-%m-%d'),
        end_date=end_date.strftime('%Y-%m-%d'),
        date_param=date_str,
        month_param=month,
        year_param=year,
        incomes=incomes,
        expenses=expenses,
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
        cat_breakdown=cat_breakdown,
        months=[(1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'), (5, 'May'), (6, 'June'),
                (7, 'July'), (8, 'August'), (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')],
        years=range(today.year - 2, today.year + 5)
    )

@reports.route('/export/csv')
@login_required
def export_csv():
    report_type = request.args.get('type', 'monthly')
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    
    incomes, expenses, _, _, _, _ = load_report_data(start_date, end_date)
    
    # Generate CSV in memory
    def generate():
        data = io.StringIO()
        writer = csv.writer(data)
        
        # Write Title
        writer.writerow([f"EXPENSE TRACKER FINANCIAL REPORT - {current_user.full_name}"])
        writer.writerow([f"Period: {start_date} to {end_date}"])
        writer.writerow([])
        
        # Write Income Table
        writer.writerow(["INCOME TRANSACTIONS"])
        writer.writerow(["Date", "Source", "Description", "Amount"])
        for inc in incomes:
            writer.writerow([inc.date, inc.source, inc.description or '', inc.amount])
            
        writer.writerow([])
        
        # Write Expense Table
        writer.writerow(["EXPENSE TRANSACTIONS"])
        writer.writerow(["Date", "Category", "Description", "Amount"])
        for exp in expenses:
            writer.writerow([exp.date, exp.category.name if exp.category else 'Other', exp.description or '', exp.amount])
            
        yield data.getvalue()
        
    response = Response(generate(), mimetype='text/csv')
    response.headers.set("Content-Disposition", "attachment", filename=f"report_{start_date}_to_{end_date}.csv")
    return response

@reports.route('/export/excel')
@login_required
def export_excel():
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    
    report_type = request.args.get('type', 'monthly')
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    
    incomes, expenses, total_income, total_expense, balance, cat_breakdown = load_report_data(start_date, end_date)
    
    # Create Excel Workbook
    wb = openpyxl.Workbook()
    
    # Sheet 1: Summary Dashboard
    ws_summary = wb.active
    ws_summary.title = "Financial Summary"
    
    # Styles
    title_font = Font(name='Segoe UI', size=16, bold=True, color='2C3E50')
    header_font = Font(name='Segoe UI', size=12, bold=True, color='FFFFFF')
    sub_header_font = Font(name='Segoe UI', size=12, bold=True, color='2C3E50')
    data_font = Font(name='Segoe UI', size=11)
    bold_data_font = Font(name='Segoe UI', size=11, bold=True)
    
    header_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid')
    income_fill = PatternFill(start_color='E2F0D9', end_color='E2F0D9', fill_type='solid')
    expense_fill = PatternFill(start_color='FCE4D6', end_color='FCE4D6', fill_type='solid')
    balance_fill = PatternFill(start_color='DDEBF7', end_color='DDEBF7', fill_type='solid')
    
    thin_border = Border(
        left=Side(style='thin', color='BFBFBF'),
        right=Side(style='thin', color='BFBFBF'),
        top=Side(style='thin', color='BFBFBF'),
        bottom=Side(style='thin', color='BFBFBF')
    )
    
    # Title Block
    ws_summary['A1'] = "Financial Summary Report"
    ws_summary['A1'].font = title_font
    ws_summary['A2'] = f"User: {current_user.full_name}"
    ws_summary['A2'].font = Font(name='Segoe UI', size=11, italic=True)
    ws_summary['A3'] = f"Period: {start_date} to {end_date}"
    ws_summary['A3'].font = Font(name='Segoe UI', size=11, italic=True)
    
    # KPI Grid
    ws_summary['B5'] = "KPI Metric"
    ws_summary['B5'].font = header_font
    ws_summary['B5'].fill = header_fill
    ws_summary['B5'].alignment = Alignment(horizontal='center')
    
    ws_summary['C5'] = "Amount"
    ws_summary['C5'].font = header_font
    ws_summary['C5'].fill = header_fill
    ws_summary['C5'].alignment = Alignment(horizontal='center')
    
    ws_summary['B6'] = "Total Income"
    ws_summary['B6'].font = data_font
    ws_summary['C6'] = total_income
    ws_summary['C6'].font = data_font
    ws_summary['C6'].number_format = '₹#,##0.00'
    ws_summary['B6'].fill = income_fill
    ws_summary['C6'].fill = income_fill
    
    ws_summary['B7'] = "Total Expenses"
    ws_summary['B7'].font = data_font
    ws_summary['C7'] = total_expense
    ws_summary['C7'].font = data_font
    ws_summary['C7'].number_format = '₹#,##0.00'
    ws_summary['B7'].fill = expense_fill
    ws_summary['C7'].fill = expense_fill
    
    ws_summary['B8'] = "Net Balance"
    ws_summary['B8'].font = bold_data_font
    ws_summary['C8'] = balance
    ws_summary['C8'].font = bold_data_font
    ws_summary['C8'].number_format = '₹#,##0.00'
    ws_summary['B8'].fill = balance_fill
    ws_summary['C8'].fill = balance_fill
    
    for row in range(5, 9):
        ws_summary[f'B{row}'].border = thin_border
        ws_summary[f'C{row}'].border = thin_border
        
    # Category Expense Breakdown Table
    ws_summary['B11'] = "Expense Category"
    ws_summary['B11'].font = header_font
    ws_summary['B11'].fill = header_fill
    ws_summary['C11'] = "Spent Amount"
    ws_summary['C11'].font = header_font
    ws_summary['C11'].fill = header_fill
    ws_summary['D11'] = "Percentage"
    ws_summary['D11'].font = header_font
    ws_summary['D11'].fill = header_fill
    
    idx = 12
    for cat_name, details in cat_breakdown.items():
        ws_summary[f'B{idx}'] = cat_name
        ws_summary[f'B{idx}'].font = data_font
        ws_summary[f'C{idx}'] = details['amount']
        ws_summary[f'C{idx}'].font = data_font
        ws_summary[f'C{idx}'].number_format = '₹#,##0.00'
        ws_summary[f'D{idx}'] = details['percentage'] / 100.0
        ws_summary[f'D{idx}'].font = data_font
        ws_summary[f'D{idx}'].number_format = '0.0%'
        
        ws_summary[f'B{idx}'].border = thin_border
        ws_summary[f'C{idx}'].border = thin_border
        ws_summary[f'D{idx}'].border = thin_border
        idx += 1
        
    # Sheet 2: Incomes
    ws_inc = wb.create_sheet(title="Incomes")
    ws_inc.append(["Date", "Source", "Description", "Amount"])
    for cell in ws_inc[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        
    for inc in incomes:
        ws_inc.append([inc.date, inc.source, inc.description or '', inc.amount])
        
    for row in ws_inc.iter_rows(min_row=2, max_row=len(incomes)+1, min_col=4, max_col=4):
        for cell in row:
            cell.number_format = '₹#,##0.00'
            
    # Sheet 3: Expenses
    ws_exp = wb.create_sheet(title="Expenses")
    ws_exp.append(["Date", "Category", "Description", "Amount"])
    for cell in ws_exp[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        
    for exp in expenses:
        ws_exp.append([exp.date, exp.category.name if exp.category else 'Other', exp.description or '', exp.amount])
        
    for row in ws_exp.iter_rows(min_row=2, max_row=len(expenses)+1, min_col=4, max_col=4):
        for cell in row:
            cell.number_format = '₹#,##0.00'
            
    # Adjust Columns sizes
    for ws in [ws_summary, ws_inc, ws_exp]:
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)
            
    # Output to stream
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    response = make_response(output.getvalue())
    response.headers.set("Content-Type", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response.headers.set("Content-Disposition", "attachment", filename=f"report_{start_date}_to_{end_date}.xlsx")
    return response

@reports.route('/export/pdf')
@login_required
def export_pdf():
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors
    
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    
    start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
    end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
    
    incomes, expenses, total_income, total_expense, balance, cat_breakdown = load_report_data(start_date, end_date)
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    story = []
    
    # Styles
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        textColor=colors.HexColor('#1f4e79'),
        spaceAfter=15
    )
    
    meta_style = ParagraphStyle(
        'DocMeta',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        textColor=colors.HexColor('#555555'),
        spaceAfter=25
    )
    
    h2_style = ParagraphStyle(
        'DocH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        textColor=colors.HexColor('#2c3e50'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#333333')
    )
    
    bold_body = ParagraphStyle(
        'DocBodyBold',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    # Document Header
    story.append(Paragraph("Financial Report Summary", title_style))
    story.append(Paragraph(f"Prepared For: {current_user.full_name} | Period: {start_date} to {end_date}", meta_style))
    
    # Summary Table (KPIs)
    summary_data = [
        [Paragraph("Metric", bold_body), Paragraph("Amount", bold_body)],
        [Paragraph("Total Income", body_style), Paragraph(f"₹{total_income:,.2f}", body_style)],
        [Paragraph("Total Expenses", body_style), Paragraph(f"₹{total_expense:,.2f}", body_style)],
        [Paragraph("Net Savings", bold_body), Paragraph(f"₹{balance:,.2f}", bold_body)]
    ]
    summary_table = Table(summary_data, colWidths=[200, 150])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.HexColor('#1f4e79')),
        ('TEXTCOLOR', (0, 0), (1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (1, -1), [colors.HexColor('#f8f9fa'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
    ]))
    # Quick fix for text color on first header row
    for col in range(2):
        summary_data[0][col].style.textColor = colors.white
        
    story.append(Paragraph("KPI Summary", h2_style))
    story.append(summary_table)
    story.append(Spacer(1, 20))
    
    # Category Expense Table
    story.append(Paragraph("Expenses by Category", h2_style))
    cat_data = [
        [Paragraph("Category", bold_body), Paragraph("Spent Amount", bold_body), Paragraph("Percentage", bold_body)]
    ]
    for cat_name, details in cat_breakdown.items():
        cat_data.append([
            Paragraph(cat_name, body_style),
            Paragraph(f"₹{details['amount']:,.2f}", body_style),
            Paragraph(f"{details['percentage']}%", body_style)
        ])
        
    cat_table = Table(cat_data, colWidths=[150, 120, 80])
    cat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (2, 0), colors.HexColor('#2c3e50')),
        ('TEXTCOLOR', (0, 0), (2, 0), colors.white),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#f8f9fa'), colors.white]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
    ]))
    for col in range(3):
        cat_data[0][col].style.textColor = colors.white
        
    story.append(cat_table)
    story.append(Spacer(1, 20))
    
    # Recent Transactions List (Unified)
    story.append(Paragraph("Transactions Log", h2_style))
    tx_data = [
        [Paragraph("Date", bold_body), Paragraph("Type", bold_body), Paragraph("Source/Category", bold_body), Paragraph("Description", bold_body), Paragraph("Amount", bold_body)]
    ]
    
    merged_tx = []
    for inc in incomes:
        merged_tx.append((inc.date, 'Income', inc.source, inc.description or '', inc.amount, '#10ac84'))
    for exp in expenses:
        merged_tx.append((exp.date, 'Expense', exp.category.name if exp.category else 'Other', exp.description or '', exp.amount, '#ff6b6b'))
        
    merged_tx.sort(key=lambda x: x[0], reverse=True)
    
    for tx in merged_tx[:30]:  # Limit to 30 to fit on report nicely
        col_type = Paragraph(tx[1], ParagraphStyle('col_type', parent=body_style, textColor=colors.HexColor(tx[5])))
        tx_data.append([
            Paragraph(str(tx[0]), body_style),
            col_type,
            Paragraph(tx[2], body_style),
            Paragraph(tx[3][:30], body_style),
            Paragraph(f"₹{tx[4]:,.2f}", bold_body)
        ])
        
    tx_table = Table(tx_data, colWidths=[80, 60, 100, 180, 80])
    tx_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4e79')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#eeeeee')),
    ]))
    for col in range(5):
        tx_data[0][col].style.textColor = colors.white
        
    story.append(tx_table)
    
    doc.build(story)
    pdf = buffer.getvalue()
    buffer.close()
    
    response = make_response(pdf)
    response.headers.set("Content-Type", "application/pdf")
    response.headers.set("Content-Disposition", "attachment", filename=f"report_{start_date}_to_{end_date}.pdf")
    return response

@reports.route('/print')
@login_required
def print_report():
    report_type = request.args.get('type', 'monthly')
    date_str = request.args.get('date', '')
    month = request.args.get('month', '', type=str)
    year = request.args.get('year', '', type=str)
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    
    start_date, end_date, title = get_report_range(report_type, date_str, month, year, start_date_str, end_date_str)
    incomes, expenses, total_income, total_expense, balance, cat_breakdown = load_report_data(start_date, end_date)
    
    return render_template(
        'reports/print.html',
        title=title,
        report_title=title,
        start_date=start_date,
        end_date=end_date,
        incomes=incomes,
        expenses=expenses,
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
        cat_breakdown=cat_breakdown
    )
