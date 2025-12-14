from django.db.models import Sum, Value, DecimalField
from django.db.models.functions import TruncMonth
from decimal import Decimal
from .models import Expense

def get_dashboard_data(user, year):
    """
    Trả dữ liệu thống kê cho dashboard:
    - monthly_totals: list float 12 tháng
    - monthly_colors: list màu dựa trên tăng/giảm so với tháng trước
    - total_prev_month, diff_abs, diff_percent
    - lowest_month, highest_month
    - baseline_index, baseline_label
    """
    qs = Expense.objects.filter(user=user, created_at__year=year)
    
    # --- Tổng theo tháng ---
    monthly_qs = qs.annotate(month=TruncMonth('created_at')) \
                   .values('month') \
                   .annotate(total=Sum('amount')) \
                   .order_by('month')
    
    monthly_map = {row['month'].month: float(row['total'] or 0) for row in monthly_qs}
    monthly_totals = [monthly_map.get(m, 0) for m in range(1, 13)]
    
    # --- Màu sắc dựa trên tăng/giảm ---
    monthly_colors = []
    prev = None
    for val in monthly_totals:
        if prev is None or val == prev:
            monthly_colors.append('rgba(79, 172, 254, 0.6)')
        elif val > prev:
            monthly_colors.append('rgba(0, 200, 83, 0.7)')  # xanh tăng
        else:
            monthly_colors.append('rgba(255, 82, 82, 0.7)')  # đỏ giảm
        prev = val
    
    # --- So sánh tháng trước ---
    from datetime import datetime
    import calendar
    now = datetime.now()
    month = now.month
    prev_month = month - 1 or 12
    total_prev_month = float(qs.filter(created_at__month=prev_month).aggregate(
        total=Sum('amount'))['total'] or 0)
    total_this_month = float(qs.filter(created_at__month=month).aggregate(
        total=Sum('amount'))['total'] or 0)
    diff_abs = total_this_month - total_prev_month
    diff_percent = (diff_abs / total_prev_month * 100) if total_prev_month else None
    
    # --- Tháng cao nhất / thấp nhất ---
    lowest_val = min(monthly_totals)
    highest_val = max(monthly_totals)
    lowest_month = monthly_totals.index(lowest_val) + 1
    highest_month = monthly_totals.index(highest_val) + 1
    
    # --- Baseline index ---
    first_expense = qs.order_by('created_at').first()
    if first_expense:
        baseline_total = float(qs.filter(created_at__year=first_expense.created_at.year,
                                         created_at__month=first_expense.created_at.month)
                              .aggregate(total=Sum('amount'))['total'] or 0)
        baseline_index = (total_this_month / baseline_total * 100) if baseline_total else None
        baseline_label = f"{first_expense.created_at.month:02d}/{first_expense.created_at.year}"
    else:
        baseline_index = None
        baseline_label = None

    return {
        'monthly_totals': monthly_totals,
        'monthly_colors': monthly_colors,
        'total_prev_month': total_prev_month,
        'diff_abs': diff_abs,
        'diff_percent': diff_percent,
        'lowest_month': {'month': lowest_month, 'total': lowest_val},
        'highest_month': {'month': highest_month, 'total': highest_val},
        'baseline_index': baseline_index,
        'baseline_label': baseline_label,
    }
