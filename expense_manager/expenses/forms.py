from django import forms
from .models import Expense, BillImage
from django.utils import timezone


class ExpenseForm(forms.ModelForm):
    """
    Form thêm chi tiêu:
    - created_at: cho phép chọn thời điểm tạo (mặc định là hiện tại nếu bỏ trống).
    - bill_image: upload ảnh bill (tạo BillImage sau khi lưu Expense).
    """
    created_at = forms.DateTimeField(
        required=False,
        label='Thời gian (ngày tạo)',
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'form-control'
        })
    )
    bill_image = forms.ImageField(
        required=False,
        label='Ảnh bill',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Expense
        fields = ['amount', 'category', 'description', 'sender', 'receiver']
        widgets = {
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'placeholder': 'Nhập số tiền'
            }),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Nội dung'
            }),
            'sender': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Người gửi'
            }),
            'receiver': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Người nhận'
            }),
        }

    def save(self, commit=True, user=None):
        """
        - Gán user nếu được truyền vào.
        - Nếu có created_at trong form → set vào instance.
        - Nếu không có → dùng timezone.now().
        - Lưu Expense, sau đó tạo BillImage nếu có bill_image.
        """
        instance = super().save(commit=False)

        if user is not None:
            instance.user = user

        ca = self.cleaned_data.get('created_at')
        if ca:
            instance.created_at = ca
        else:
            if not instance.pk:  # chỉ set nếu tạo mới
                instance.created_at = timezone.now()

        if commit:
            instance.save()

            bill = self.cleaned_data.get('bill_image')
            if bill:
                BillImage.objects.create(expense=instance, image=bill)

        return instance


class ExpenseFilterForm(forms.Form):
    """Form bộ lọc danh sách chi tiêu."""
    start_date = forms.DateField(
        required=False,
        label='Từ ngày',
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        })
    )
    end_date = forms.DateField(
        required=False,
        label='Đến ngày',
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control'
        })
    )
    category = forms.ChoiceField(
        required=False,
        label='Thể loại',
        choices=[('', 'Tất cả')] + list(Expense._meta.get_field('category').choices),
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    sort_by = forms.ChoiceField(
        required=False,
        label='Sắp xếp',
        choices=[
            ('-created_at', 'Mới nhất'),
            ('created_at', 'Cũ nhất'),
            ('-amount', 'Số tiền ↓'),
            ('amount', 'Số tiền ↑'),
        ],
        widget=forms.Select(attrs={'class': 'form-control'})
    )


# Alias để giữ tương thích với import cũ
FilterForm = ExpenseFilterForm