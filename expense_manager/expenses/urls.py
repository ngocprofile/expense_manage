from django.urls import path
from . import views

urlpatterns = [
    path('add/', views.form_add_expense, name='form_add_expense'),
    path('expenses_list/', views.expense_list, name='expense_list'),
    path('expenses/<int:pk>/', views.expense_detail_view, name='expense_detail'),
    path('expense/<int:pk>/delete/', views.expense_delete, name='expense_delete'),
]
