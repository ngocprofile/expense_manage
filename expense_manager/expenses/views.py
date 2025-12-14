from decimal import Decimal
from calendar import monthrange
from django.utils import timezone
from django.shortcuts import render , redirect
from django.db.models import Sum, Count, Value, DecimalField
from django.db.models.functions import TruncMonth, TruncDay, Coalesce
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404
from django.utils import timezone
import logging
from django.db.models import F
from django.db.models.functions import TruncMonth, TruncDay

from .models import Expense , BillImage
from .forms import ExpenseForm , ExpenseFilterForm

# Thiết lập logger
logger = logging.getLogger(__name__)

@login_required
def form_add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES)
        if form.is_valid():
            form.save(user=request.user)  # truyền user vào form.save()
            return redirect('expense_list')  # chuyển hướng đến danh sách chi tiêu sau khi lưu thành công
    else:
        form = ExpenseForm()

    return render(request, 'expenses/form_add_expense.html', {'form': form})
@login_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        expense.delete()
        return redirect('expense_list')
    return redirect('expense_list')
@login_required
def home_view(request):
    if not request.user.is_authenticated:
        return redirect('login')

    user = request.user
    now = timezone.localtime()

    year = int(request.GET.get('year', now.year))
    month = int(request.GET.get('month', now.month))

    # ---- Tổng chi theo năm/tháng/ngày ----
    agg_total = lambda qs: qs.aggregate(
        total=Coalesce(Sum('amount'), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2))
    )['total']

    qs_user = Expense.objects.filter(user=user)

    total_year = agg_total(qs_user.filter(created_at__year=year))
    total_month = agg_total(qs_user.filter(created_at__year=year, created_at__month=month))
    total_day = agg_total(qs_user.filter(created_at__date=now.date()))

    count_items_month = qs_user.filter(created_at__year=year, created_at__month=month).count()

    # ---- Dữ liệu theo tháng trong năm ----
    months_1_12 = list(range(1, 13))
    monthly_qs = (
        qs_user.filter(created_at__year=year)
        .annotate(m=TruncMonth('created_at'))
        .values('m')
        .annotate(total=Sum('amount'))
        .order_by('m')
    )

    monthly_map = {row['m'].month: row['total'] or Decimal('0') for row in monthly_qs}
    monthly_amounts = [float(monthly_map.get(m, Decimal('0'))) for m in months_1_12]
    monthly_labels = [f"{m:02d}/{year}" for m in months_1_12]

    # ---- Tô màu biểu đồ theo tăng/giảm ----
    monthly_colors = []
    prev = None
    for val in monthly_amounts:
        if prev is None or val == prev:
            monthly_colors.append('rgba(79, 172, 254, 0.6)')  # mặc định
        elif val > prev:
            monthly_colors.append('rgba(0, 200, 83, 0.7)')    # tăng → xanh
        else:
            monthly_colors.append('rgba(255, 82, 82, 0.7)')   # giảm → đỏ
        prev = val

    # ---- Dữ liệu theo ngày trong tháng ----
    days_in_month = monthrange(year, month)[1]
    daily_qs = (
        qs_user.filter(created_at__year=year, created_at__month=month)
        .annotate(d=TruncDay('created_at'))
        .values('d')
        .annotate(total=Sum('amount'))
        .order_by('d')
    )
    daily_map = {row['d'].day: row['total'] or Decimal('0') for row in daily_qs}
    daily_labels = [f"{d:02d}/{month:02d}" for d in range(1, days_in_month + 1)]
    daily_amounts = [float(daily_map.get(d, Decimal('0'))) for d in range(1, days_in_month + 1)]

    # ---- So sánh tháng trước ----
    prev_month = month - 1
    prev_year = year
    if prev_month == 0:
        prev_month = 12
        prev_year = year - 1

    total_prev_month = agg_total(qs_user.filter(created_at__year=prev_year, created_at__month=prev_month))
    diff_abs = float(total_month - total_prev_month)
    diff_percent = float((total_month - total_prev_month) / total_prev_month * 100) if total_prev_month != 0 else None

    # ---- Chỉ số baseline ----
    first_expense = qs_user.order_by('created_at').first()
    baseline_index = None
    baseline_label = None
    if first_expense:
        baseline_year = first_expense.created_at.year
        baseline_month = first_expense.created_at.month
        baseline_total = agg_total(qs_user.filter(created_at__year=baseline_year, created_at__month=baseline_month))
        baseline_label = f"{baseline_month:02d}/{baseline_year}"
        if baseline_total and baseline_total != 0:
            baseline_index = float((total_month / baseline_total) * 100)

    # ---- Tháng thấp nhất/cao nhất ----
    all_months_qs = (
        qs_user
        .annotate(m=TruncMonth('created_at'))
        .values('m')
        .annotate(total=Coalesce(Sum('amount'), Value(0), output_field=DecimalField(max_digits=14, decimal_places=2)))
        .order_by('m')
    )
    lowest_month = highest_month = None
    all_months = list(all_months_qs)
    if all_months:
        lowest_row = min(all_months, key=lambda r: r['total'])
        highest_row = max(all_months, key=lambda r: r['total'])
        lowest_month = {'label': f"{lowest_row['m'].month:02d}/{lowest_row['m'].year}", 'total': float(lowest_row['total'] or 0)}
        highest_month = {'label': f"{highest_row['m'].month:02d}/{highest_row['m'].year}", 'total': float(highest_row['total'] or 0)}

    # ---- Danh sách năm/tháng cho filter ----
    years = list(range(2020, now.year + 6))  # từ 2020 đến hiện tại + 5 năm
    months = list(range(1, 13))

    context = {
        'year': year,
        'month': month,
        'years': years,
        'months': months,
        'total_year': float(total_year),
        'total_month': float(total_month),
        'total_day': float(total_day),
        'count_items_month': count_items_month,
        'total_prev_month': float(total_prev_month),
        'diff_abs': diff_abs,
        'diff_percent': diff_percent,
        'baseline_label': baseline_label,
        'baseline_index': baseline_index,
        'lowest_month': lowest_month,
        'highest_month': highest_month,
        'monthly_labels': monthly_labels,
        'monthly_amounts': monthly_amounts,
        'monthly_colors': monthly_colors,
        'daily_labels': daily_labels,
        'daily_amounts': daily_amounts,
    }

    return render(request, 'expenses/home.html', context)

@login_required(login_url='login')
def expense_list(request):
    user = request.user
    qs = Expense.objects.filter(user=user).order_by('-created_at')

    # Lọc theo GET params
    form = ExpenseFilterForm(request.GET)
    if form.is_valid():
        start_date = form.cleaned_data.get('start_date')
        end_date = form.cleaned_data.get('end_date')
        category = form.cleaned_data.get('category')
        sort_by = form.cleaned_data.get('sort_by') or '-created_at'

        if start_date:
            qs = qs.filter(created_at__date__gte=start_date)
        if end_date:
            qs = qs.filter(created_at__date__lte=end_date)
        if category:
            qs = qs.filter(category=category)

        qs = qs.order_by(sort_by)

    # Phân trang
    paginator = Paginator(qs, 10)  # 10 khoản chi / trang
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'form': form,
        'page_obj': page_obj,
    }
    return render(request, 'expenses/expense_list.html', context)

@login_required
def expense_detail_view(request, pk):
    """
    Hiển thị chi tiết một khoản chi theo ID (pk).
    Chỉ hiển thị nếu khoản chi thuộc user hiện tại.
    In thông tin chi tiết ra terminal và truyền dữ liệu vào frontend.
    """
    # Retrieve the expense, ensuring it belongs to the current user
    expense = get_object_or_404(Expense, pk=pk, user=request.user)

    # Prepare formatted amount for display (handle decimal_places=3)
    formatted_amount = "{:,.0f}".format(float(expense.amount)).replace(",", ".")

    # Log expense details to terminal
    logger.info(f"Expense ID: {expense.id}")
    logger.info(f"User: {request.user.username}")
    logger.info(f"Amount: {expense.amount} (Formatted: {formatted_amount})")
    logger.info(f"Category: {expense.get_category_display()}")
    logger.info(f"Description: {expense.description}")
    logger.info(f"Sender: {expense.sender}")
    logger.info(f"Receiver: {expense.receiver}")
    logger.info(f"Created At: {expense.created_at.strftime('%d/%m/%Y %H:%M')}")
    logger.info(f"Spent At: {expense.spent_at.strftime('%d/%m/%Y %H:%M') if expense.spent_at else 'None'}")
    
    # Log bill images using correct related_name ('images')
    images = expense.images.all()
    if images.exists():
        logger.info(f"Bill Images: {len(images)} found")
        for idx, img in enumerate(images, 1):
            logger.info(f"Image {idx}: {img.image.url}")
    else:
        logger.info("Bill Images: None")

    # Prepare context for the template
    context = {
        'expense': expense,
        'formatted_amount': formatted_amount,  # e.g., "30.000"
    }

    return render(request, 'expenses/expense_detail.html', context)