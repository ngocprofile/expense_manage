from django.urls import path
from . import views

urlpatterns = [
    path('view_report/', views.view_report, name='view_report'),
    path('export_excel/', views.export_expense_excel, name='export_expense_excel'),
    path('export_pdf/', views.export_expense_pdf, name='export_expense_pdf'),
]
