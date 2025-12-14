from django.db import models
from django.conf import settings

class ExpenseCategory(models.TextChoices):
    FOOD = 'food', 'Ăn uống'
    SHOPPING = 'shopping', 'Mua sắm'
    ENTERTAINMENT = 'entertainment', 'Giải trí'
    EDUCATION = 'education', 'Học hành'
    TRANSPORT = 'transport', 'Di chuyển'
    HOUSING = 'housing', 'Nhà ở'
    OTHER = 'other', 'Khác'

class Expense(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='expenses')
    amount = models.DecimalField(max_digits=14, decimal_places=3)
    category = models.CharField(max_length=32, choices=ExpenseCategory.choices, default=ExpenseCategory.OTHER)
    description = models.CharField(max_length=255, blank=True)
    sender = models.CharField(max_length=255, blank=True)
    receiver = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)  # thời điểm tạo
    spent_at = models.DateTimeField(null=True, blank=True)  # nếu muốn set thời điểm phát sinh (mặc định None)

    def __str__(self):
        return f'{self.user} - {self.amount} - {self.category}'

class BillImage(models.Model):
    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='bills/%Y/%m/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
