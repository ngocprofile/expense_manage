from django.contrib import admin
from .models import User, UserInformation, ActivationToken

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'user_code', 'status', 'is_active', 'date_joined')
    list_filter = ('status', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'user_code')

@admin.register(UserInformation)
class UserInformationAdmin(admin.ModelAdmin):
    list_display = ('user', 'full_name', 'phone', 'updated_at')
    search_fields = ('user__username', 'full_name', 'phone')

@admin.register(ActivationToken)
class ActivationTokenAdmin(admin.ModelAdmin):
    list_display = ('user', 'token', 'used', 'created_at', 'expires_at')
    list_filter = ('used',)
    search_fields = ('user__username', 'token')
