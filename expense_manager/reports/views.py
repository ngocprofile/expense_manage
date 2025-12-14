from django.shortcuts import render, redirect
from datetime import datetime
from decimal import Decimal
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from expenses.models import Expense
from django.db.models import Sum
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.utils import timezone
from openpyxl.utils import get_column_letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import landscape, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import locale
# ===== Trang xem báo cáo =====
@login_required
def view_report(request):
    user = request.user
    year = int(request.GET.get('year', datetime.now().year))
    month = int(request.GET.get('month', datetime.now().month))

    # Lọc dữ liệu chi tiêu của user theo tháng/năm
    expenses = Expense.objects.filter(
        user=user,
        created_at__year=year,
        created_at__month=month
    ).order_by('created_at')

    # Tổng chi
    total = expenses.aggregate(total=Sum('amount'))['total'] or Decimal('0')

    # Dữ liệu cho biểu đồ theo ngày
    daily_labels = []
    daily_amounts_dict = {}
    for e in expenses:
        day_str = e.created_at.strftime('%d/%m')
        daily_labels.append(day_str) if day_str not in daily_labels else None
        daily_amounts_dict[day_str] = daily_amounts_dict.get(day_str, 0) + float(e.amount)
    daily_labels = sorted(daily_amounts_dict.keys(), key=lambda x: datetime.strptime(x, '%d/%m'))
    daily_amounts = [daily_amounts_dict[d] for d in daily_labels]

    # Dữ liệu cho biểu đồ theo category
    category_labels = []
    category_amounts_dict = {}
    for e in expenses:
        category_labels.append(e.category) if e.category not in category_labels else None
        category_amounts_dict[e.category] = category_amounts_dict.get(e.category, 0) + float(e.amount)
    category_labels = sorted(category_amounts_dict.keys())
    category_amounts = [category_amounts_dict[c] for c in category_labels]

    context = {
        'year': year,
        'month': month,
        'expenses': expenses,
        'total': total,
        'daily_labels': daily_labels,
        'daily_amounts': daily_amounts,
        'category_labels': category_labels,
        'category_amounts': category_amounts,
    }

    return render(request, 'reports/view_report.html', context)

# Hàm định dạng tiền tệ chuẩn Việt Nam
def format_currency(amount):
    return f"{amount:,.0f} ₫".replace(",", ".")

# ===== Xuất Excel =====
def export_expense_excel(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    year = int(request.GET.get('year', timezone.now().year))
    month = int(request.GET.get('month', timezone.now().month))

    qs = Expense.objects.filter(user=user, created_at__year=year, created_at__month=month).order_by('created_at')

    wb = Workbook()
    ws = wb.active
    ws.title = f"Chi tiêu {month:02d}-{year}"

    # Title Row
    title = f"Báo cáo các khoản chi tiêu trong tháng {month:02d}/{year}"
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=5)
    title_cell = ws.cell(row=1, column=1)
    title_cell.value = title
    title_font = Font(name="Arial", bold=True, size=14, color="000000")
    title_fill = PatternFill(start_color="E6F3FF", end_color="E6F3FF", fill_type="solid")
    title_cell.font = title_font
    title_cell.fill = title_fill
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 30

    # Header
    headers = ['Ngày', 'Nội dung', 'Người nhận', 'Thể loại', 'Số tiền (₫)']
    ws.append(headers)
    header_font = Font(name="Arial", bold=True, size=12, color="FFFFFF")
    header_fill = PatternFill(start_color="005566", end_color="005566", fill_type="solid")
    for col_num, _ in enumerate(headers, 1):
        cell = ws.cell(row=2, column=col_num)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

    # Data
    total_amount = Decimal('0')
    data_font = Font(name="Arial", size=10, color="000000")
    for row_num, e in enumerate(qs, start=3):
        row = [
            e.created_at.strftime('%d/%m/%Y'),
            e.description,
            e.receiver,
            e.category,
            float(e.amount)
        ]
        ws.append(row)
        for col_num, value in enumerate(row, 1):
            cell = ws.cell(row=row_num, column=col_num)
            cell.font = data_font
            cell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
            if col_num == 5:  # Cột Số tiền
                cell.value = format_currency(float(e.amount))
                cell.alignment = Alignment(horizontal='right', vertical='center', wrap_text=True)
        total_amount += e.amount

    # Tổng
    ws.append(['', '', '', 'Tổng chi', format_currency(float(total_amount))])
    total_row = ws.max_row
    total_font = Font(name="Arial", bold=True, size=12, color="000000")
    total_fill = PatternFill(start_color="F5F5F5", end_color="F5F5F5", fill_type="solid")
    for col in range(1, 6):
        cell = ws.cell(row=total_row, column=col)
        cell.font = total_font
        cell.fill = total_fill
        cell.alignment = Alignment(horizontal='right' if col < 5 else 'right', vertical='center')
        if col == 5:
            cell.alignment = Alignment(horizontal='right', vertical='center')

    # Điều chỉnh kích thước cột
    for col_num in range(1, 6):  # Từ cột 1 đến 5
        max_length = 0
        column = get_column_letter(col_num)
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=col_num, max_col=col_num):
            for cell in row:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column].width = adjusted_width

    # Điều chỉnh chiều cao hàng
    for row in range(2, ws.max_row + 1):
        ws.row_dimensions[row].height = 25

    # Border
    thin_border = Border(left=Side(style='thin'), right=Side(style='thin'),
                        top=Side(style='thin'), bottom=Side(style='thin'))
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, min_col=1, max_col=5):
        for cell in row:
            cell.border = thin_border

    # Response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    filename = f"Chi_tieu_{month:02d}_{year}.xlsx"
    response['Content-Disposition'] = f'attachment; filename={filename}'
    wb.save(response)
    return response

# ===== Xuất PDF =====
def export_expense_pdf(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    year = int(request.GET.get('year', timezone.now().year))
    month = int(request.GET.get('month', timezone.now().month))

    qs = Expense.objects.filter(user=user, created_at__year=year, created_at__month=month).order_by('created_at')

    response = HttpResponse(content_type='application/pdf')
    filename = f"Chi_tieu_{month:02d}_{year}.pdf"
    response['Content-Disposition'] = f'attachment; filename={filename}'

    from reportlab.lib.pagesizes import landscape, A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

    # Create PDF document
    doc = SimpleDocTemplate(response, pagesize=landscape(A4))
    elements = []

    # Register font with fallback
    try:
        pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/arial.ttf'))
        pdfmetrics.registerFont(TTFont('Arial-Bold', 'C:/Windows/Fonts/arialbd.ttf'))
    except:
        pdfmetrics.registerFont(TTFont('Arial', 'Helvetica'))
        pdfmetrics.registerFont(TTFont('Arial-Bold', 'Helvetica-Bold'))

    # Title
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name='Title',
        fontName='Arial-Bold',
        fontSize=16,
        textColor=colors.HexColor('#005566'),
        spaceAfter=20,
        alignment=1
    )
    title = Paragraph(f"Báo cáo các khoản chi tiêu trong tháng {month:02d}/{year}", title_style)
    elements.append(title)

    # Prepare data for table
    data = []
    data.append(['Ngày', 'Nội dung', 'Người nhận', 'Thể loại', 'Số tiền (₫)'])
    
    # Data rows
    total_amount = Decimal('0')
    content_style = ParagraphStyle(
        name='Content',
        fontName='Arial',
        fontSize=10,
        leading=12,
        wordWrap='CJK'
    )
    for e in qs:
        amount_str = format_currency(float(e.amount))
        data.append([
            Paragraph(e.created_at.strftime('%d/%m/%Y'), content_style),
            Paragraph(str(e.description), content_style),
            Paragraph(str(e.receiver), content_style),
            Paragraph(str(e.category), content_style),
            Paragraph(amount_str, ParagraphStyle(name='Amount', fontName='Arial', fontSize=10, leading=12, alignment=2))
        ])
        total_amount += e.amount
    
    # Total row
    total_amount_str = format_currency(float(total_amount))
    data.append([
        '', '', '',
        Paragraph('Tổng chi', ParagraphStyle(name='TotalLabel', fontName='Arial-Bold', fontSize=12)),
        Paragraph(total_amount_str, ParagraphStyle(name='TotalAmount', fontName='Arial-Bold', fontSize=12, alignment=2))
    ])

    # Tính toán chiều rộng cột
    col_widths = [80, 300, 120, 80, 100]
    for row in data[1:-1]:
        for i, cell in enumerate(row):
            if isinstance(cell, Paragraph):
                text = cell.text
                if i == 1:  # Cột Nội dung
                    col_widths[i] = max(col_widths[i], min(len(text) * 5, 400))
                else:
                    col_widths[i] = max(col_widths[i], min(len(text) * 8, 150))

    # Create table
    table = Table(data, colWidths=col_widths)
    table_style = TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#005566')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('FONTNAME', (0, 0), (-1, 0), 'Arial-Bold'),
        ('FONTNAME', (0, 1), (-1, -2), 'Arial'),
        ('FONTNAME', (0, -1), (-1, -1), 'Arial-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('FONTSIZE', (0, 1), (-1, -2), 10),
        ('FONTSIZE', (0, -1), (-1, -1), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#F5F5F5')),
        ('ROWHEIGHT', (0, 0), (-1, -1), 25)
    ])
    table.setStyle(table_style)
    elements.append(table)

    # Build PDF
    doc.build(elements)
    return response