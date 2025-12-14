from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
import requests

from .forms import RegisterForm, LoginForm, ForgotPasswordForm, ResetPasswordForm, ProfileForm
from .models import UserInformation, User
from .forms import style_form
from .models import ActivationToken, AccountStatus, User


# Gắn class CSS và placeholder cho form
def style_form(form):
    for field_name, field in form.fields.items():
        if not field.widget.attrs.get('class'):
            field.widget.attrs['class'] = 'form-control'
        if not field.widget.attrs.get('placeholder'):
            field.widget.attrs['placeholder'] = field.label
    return form


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegisterForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            token_obj = ActivationToken.create_for_user(user, lifetime_hours=24)
            messages.success(request, f'Đăng ký thành công! Token của bạn: {token_obj.token}')
            login(request, user)
            return redirect('home')
        else:
            # In ra lỗi chi tiết của form trên console
            print("Form errors:", form.errors)
            # Nếu muốn in cả JSON chi tiết
            # import json
            # print("Form errors JSON:", json.dumps(form.errors, indent=4))
            messages.error(request, 'Có lỗi ở form. Vui lòng kiểm tra.')
    else:
        form = RegisterForm()

    return render(request, 'users/register.html', {'form': form})


# --- View JSON cho API proxy nếu muốn ---
def get_provinces(request):
    """Trả về danh sách tỉnh dưới dạng JSON để frontend dùng fetch"""
    try:
        response = requests.get("https://provinces.open-api.vn/api/?depth=1", timeout=5)
        response.raise_for_status()
        data = response.json()
        return JsonResponse(data, safe=False)
    except requests.RequestException:
        return JsonResponse([], safe=False)

def get_districts(request, province_code):
    """Trả về danh sách huyện của một tỉnh"""
    try:
        response = requests.get(f"https://provinces.open-api.vn/api/p/{province_code}?depth=2", timeout=5)
        response.raise_for_status()
        data = response.json().get('districts', [])
        return JsonResponse(data, safe=False)
    except requests.RequestException:
        return JsonResponse([], safe=False)

def get_wards(request, district_code):
    """Trả về danh sách xã của một huyện"""
    try:
        response = requests.get(f"https://provinces.open-api.vn/api/d/{district_code}?depth=2", timeout=5)
        response.raise_for_status()
        data = response.json().get('wards', [])
        return JsonResponse(data, safe=False)
    except requests.RequestException:
        return JsonResponse([], safe=False)



def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    form = LoginForm(request, data=request.POST or None)
    form = style_form(form)
    if request.method == 'POST':
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if user.status != AccountStatus.ACTIVE:
                user.status = AccountStatus.ACTIVE
                user.save(update_fields=['status'])
            ActivationToken.objects.filter(
                user=user, used=False, expires_at__gt=timezone.now()
            ).order_by('-created_at').update(used=True)
            return redirect('home')
        else:
            messages.error(request, 'Sai tên đăng nhập hoặc mật khẩu.')

    return render(request, 'users/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    return redirect('login')


def password_reset_request(request):
    if request.method == "POST":
        form = ForgotPasswordForm(request.POST)
        form = style_form(form)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                uid = urlsafe_base64_encode(force_bytes(user.pk))
                token = default_token_generator.make_token(user)
                reset_link = request.build_absolute_uri(
                    f'/users/password-reset-confirm/{uid}/{token}/'
                )

                send_mail(
                    subject="Khôi phục mật khẩu",
                    message=f"Nhấn vào link sau để đặt lại mật khẩu: {reset_link}",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[email],
                )
                messages.success(request, "Đã gửi link khôi phục mật khẩu tới email.")
                return redirect('login')
            except User.DoesNotExist:
                messages.error(request, "Email không tồn tại trong hệ thống.")
    else:
        form = style_form(ForgotPasswordForm())

    return render(request, 'users/password_reset_request.html', {'form': form})


def password_reset_confirm(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    # Kiểm tra tính hợp lệ của token
    if user is not None and default_token_generator.check_token(user, token):
        validlink = True
        
        # Nếu link đúng -> Xử lý Form
        if request.method == "POST":
            form = ResetPasswordForm(request.POST)
            # form = style_form(form) # Nếu bạn có hàm style này thì bỏ comment
            if form.is_valid():
                new_password = form.cleaned_data['password']
                user.set_password(new_password)
                user.save()
                return redirect('password_reset_confirm')
        else:
            form = ResetPasswordForm()
            # form = style_form(form) # Nếu bạn có hàm style này thì bỏ comment

        # Render trang với form và validlink=True
        return render(request, 'users/password_reset_confirm.html', {
            'form': form, 
            'validlink': True
        })
    
    else:
        # Nếu link sai -> Render trang với validlink=False (để hiện thông báo lỗi trong HTML)
        return render(request, 'users/password_reset_confirm.html', {
            'validlink': False
        })


def password_reset_complete(request):
    return render(request, 'users/password_reset_complete.html')

@login_required
def profile_view(request):
    user = request.user

    # Lấy thông tin hoặc tạo mới nếu chưa có
    try:
        user_info = user.info
    except UserInformation.DoesNotExist:
        user_info = UserInformation(user=user)

    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=user_info, user=user)
        if form.is_valid():
            form.save(user)
            messages.success(request, "Cập nhật thông tin thành công!")
            return redirect('profile')
        else:
            # In lỗi chi tiết ra console để debug
            print("Form errors:", form.errors)
            messages.error(request, "Có lỗi khi cập nhật thông tin. Vui lòng kiểm tra lại.")
    else:
        form = ProfileForm(instance=user_info, user=user)

    return render(request, 'users/profile.html', {'form': form})
