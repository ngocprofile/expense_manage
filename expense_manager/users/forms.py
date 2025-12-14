from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import User, UserInformation


class RegisterForm(UserCreationForm):
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    full_name = forms.CharField(
        required=False, max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    phone = forms.CharField(
        required=False, max_length=32,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    province = forms.CharField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'province-select'})
    )
    district = forms.CharField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'district-select'})
    )
    ward = forms.CharField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'ward-select'})
    )
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    avatar = forms.ImageField(required=False)

    class Meta:
        model = User
        fields = (
            'username', 'email', 'password1', 'password2',
            'full_name', 'phone', 'province', 'district', 'ward', 'date_of_birth', 'avatar'
        )

    # Bỏ validate chọn hợp lệ cho các dropdown từ API
    def clean_province(self):
        return self.cleaned_data.get('province', '')

    def clean_district(self):
        return self.cleaned_data.get('district', '')

    def clean_ward(self):
        return self.cleaned_data.get('ward', '')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.status = 'pending'  # mặc định pending
        if commit:
            user.save()
            info, _ = UserInformation.objects.get_or_create(user=user)
            info.full_name = self.cleaned_data.get('full_name', '')
            info.phone = self.cleaned_data.get('phone', '')

            # Ghép address từ 3 dropdown
            province = self.cleaned_data.get('province', '')
            district = self.cleaned_data.get('district', '')
            ward = self.cleaned_data.get('ward', '')
            address_parts = [p for p in [ward, district, province] if p]  # xếp từ nhỏ đến lớn
            info.address = " / ".join(address_parts)

            info.date_of_birth = self.cleaned_data.get('date_of_birth', None)
            if self.cleaned_data.get('avatar'):
                info.avatar = self.cleaned_data['avatar']
            info.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tên đăng nhập'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Mật khẩu'})
    )


class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Nhập email của bạn'})
    )


class ResetPasswordForm(forms.Form):
    password = forms.CharField(
        label="Mật khẩu mới",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Nhập mật khẩu mới'})
    )
    confirm_password = forms.CharField(
        label="Xác nhận mật khẩu",
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Nhập lại mật khẩu'})
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            raise forms.ValidationError("Mật khẩu xác nhận không khớp.")
        return cleaned_data
    
class ProfileForm(forms.ModelForm):
    email = forms.EmailField(required=True, label="Email")
    province = forms.CharField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'province-select'})
    )
    district = forms.CharField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'district-select'})
    )
    ward = forms.CharField(
        required=False,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'ward-select'})
    )

    class Meta:
        model = UserInformation
        fields = ['full_name', 'phone', 'date_of_birth', 'avatar']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['email'].initial = user.email
            self.fields['email'].widget.attrs.update({'class': 'form-control'})

            # Nếu đã có address, tách thành 3 phần
            if hasattr(user, 'userinformation') and user.userinformation.address:
                parts = [p.strip() for p in user.userinformation.address.split(',')]
                if len(parts) == 3:
                    self.fields['ward'].initial = parts[0]
                    self.fields['district'].initial = parts[1]
                    self.fields['province'].initial = parts[2]

        for field_name, field in self.fields.items():
            field.widget.attrs.setdefault('class', 'form-control')

    def save(self, user, commit=True):
        # Lưu email vào User
        user.email = self.cleaned_data['email']
        user.save()

        # Lưu thông tin phụ
        profile = super().save(commit=False)

        # Ghép chuỗi address từ 3 dropdown
        province = self.cleaned_data.get('province', '')
        district = self.cleaned_data.get('district', '')
        ward = self.cleaned_data.get('ward', '')
        profile.address = ', '.join(filter(None, [ward, district, province]))

        profile.user = user
        if commit:
            profile.save()
        return profile

    
class style_form(forms.Form):
    pass