from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import secrets


class AccountStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    ACTIVE = 'active', 'Active'
    DISABLED = 'disabled', 'Disabled'


def generate_user_code():
    # Mã ngắn gọn, dễ nhìn (8 ký tự base32 không lẫn lộn)
    return secrets.token_hex(4).upper()  # ví dụ: 'A1B2C3D4'


class User(AbstractUser):
    # Bảng "accounts"
    user_code = models.CharField(max_length=20, unique=True, default=generate_user_code)
    status = models.CharField(
        max_length=16,
        choices=AccountStatus.choices,
        default=AccountStatus.PENDING
    )
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.username} ({self.user_code})"


class UserInformation(models.Model):
    # Bảng "usersInformation"
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='info')
    full_name = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    
    # Thay address cũ bằng 3 trường riêng
    province = models.CharField(max_length=100, blank=True)
    district = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    
    date_of_birth = models.DateField(blank=True, null=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Info of {self.user.username}"



class ActivationToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activation_tokens')
    token = models.CharField(max_length=128, unique=True)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)

    @staticmethod
    def generate_token():
        # Token dài, an toàn
        return secrets.token_urlsafe(32)

    @classmethod
    def create_for_user(cls, user, lifetime_hours=24):
        now = timezone.now()
        return cls.objects.create(
            user=user,
            token=cls.generate_token(),
            created_at=now,
            expires_at=now + timezone.timedelta(hours=lifetime_hours),
            used=False,
        )

    def __str__(self):
        return f"ActivationToken({self.user.username}, used={self.used})"
