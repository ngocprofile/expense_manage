from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),

    # Quên mật khẩu
    path('password-reset/', views.password_reset_request, name='password_reset'),
    path('password-reset-confirm/<uidb64>/<token>/', views.password_reset_confirm, name='password_reset_confirm'),
    path('password-reset-complete/', views.password_reset_complete, name='password_reset_complete'),

    # --- API địa chỉ ---
    path('api/provinces/', views.get_provinces, name='api_provinces'),
    path('api/districts/<str:province_code>/', views.get_districts, name='api_districts'),
    path('api/wards/<str:district_code>/', views.get_wards, name='api_wards'),
]
