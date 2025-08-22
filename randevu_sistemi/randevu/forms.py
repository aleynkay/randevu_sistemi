from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from django.utils import timezone
from .models import Customer, ServiceProvider, Appointment


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['date', 'time', 'description']
        widgets = {
            'date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
                'min': timezone.now().date().strftime('%Y-%m-%d')  # Geçmiş tarih seçilemesin
            }),
            'time': forms.TimeInput(attrs={
                'type': 'time',
                'class': 'form-control'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Randevu açıklaması (opsiyonel)'
            }),
        }
        labels = {
            'date': 'Tarih',
            'time': 'Saat',
            'description': 'Açıklama'
        }

    def clean_date(self):
        date = self.cleaned_data['date']
        if date < timezone.now().date():
            raise forms.ValidationError("Geçmiş bir tarih seçemezsiniz.")
        return date


class CustomerRegisterForm(forms.ModelForm):
    username = forms.CharField(
        max_length=150,
        label="Kullanıcı Adı",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Kullanıcı adınızı girin'
        })
    )
    email = forms.EmailField(
        label="E-posta",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'E-posta adresinizi girin'
        })
    )
    password1 = forms.CharField(
        label="Şifre",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifrenizi girin'
        })
    )
    password2 = forms.CharField(
        label="Şifre (Tekrar)",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifrenizi tekrar girin'
        })
    )

    class Meta:
        model = Customer
        fields = ['phone']
        labels = {
            'phone': 'Telefon Numarası'
        }
        widgets = {
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Telefon numaranızı girin'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Şifreler eşleşmiyor.")

        if password1 and len(password1) < 6:
            raise forms.ValidationError("Şifre en az 6 karakter olmalıdır.")

        return cleaned_data

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Bu kullanıcı adı zaten kullanılıyor.")
        return username

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Bu e-posta adresi zaten kullanılıyor.")
        return email

    def save(self, commit=True):
        try:
            # Önce User'ı oluştur
            user = User.objects.create_user(
                username=self.cleaned_data['username'],
                email=self.cleaned_data['email'],
                password=self.cleaned_data['password1']
            )
            print(f"User oluşturuldu: {user.username}")

            # Sonra Customer'ı oluştur
            customer = Customer(
                user=user,
                phone=self.cleaned_data.get('phone', '')
            )

            if commit:
                customer.save()
                print(f"Customer oluşturuldu: {customer.user.username}")

            return customer

        except Exception as e:
            print(f"Customer kayıt hatası: {e}")
            # Hata durumunda User'ı sil
            if 'user' in locals():
                user.delete()
            raise e


class ProviderRegisterForm(forms.ModelForm):
    username = forms.CharField(
        max_length=150,
        label="Kullanıcı Adı",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Kullanıcı adınızı girin'
        })
    )
    password1 = forms.CharField(
        label="Şifre",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifrenizi girin'
        })
    )
    password2 = forms.CharField(
        label="Şifre (Tekrar)",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifrenizi tekrar girin'
        })
    )

    class Meta:
        model = ServiceProvider
        fields = ['business_name', 'phone', 'email', 'address', 'city', 'district']
        labels = {
            'business_name': 'İşletme Adı',
            'phone': 'Telefon Numarası',
            'email': 'E-posta',
            'address': 'Adres',
            'city': 'Şehir',
            'district': 'İlçe'
        }
        widgets = {
            'business_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'İşletme adınızı girin'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Telefon numaranızı girin'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'E-posta adresinizi girin'
            }),
            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'İşletme adresinizi girin'
            }),
            'city': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Şehir'
            }),
            'district': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'İlçe'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Şifreler eşleşmiyor.")

        if password1 and len(password1) < 6:
            raise forms.ValidationError("Şifre en az 6 karakter olmalıdır.")

        return cleaned_data

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("Bu kullanıcı adı zaten kullanılıyor.")
        return username

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Bu e-posta adresi zaten kullanılıyor.")
        elif ServiceProvider.objects.filter(email=email).exists():
            raise forms.ValidationError("Bu e-posta adresi zaten kullanılıyor.")
        return email

    def save(self, commit=True):
        try:
            # Önce User'ı oluştur
            user = User.objects.create_user(
                username=self.cleaned_data['username'],
                email=self.cleaned_data['email'],
                password=self.cleaned_data['password1']
            )
            print(f"User oluşturuldu: {user.username}")

            # Sonra ServiceProvider'ı oluştur
            provider = ServiceProvider(
                user=user,
                business_name=self.cleaned_data['business_name'],
                phone=self.cleaned_data['phone'],
                email=self.cleaned_data['email'],
                address=self.cleaned_data['address'],
                city=self.cleaned_data['city'],
                district=self.cleaned_data['district'],
                approved=False  # Başlangıçta onaysız
            )

            if commit:
                provider.save()
                print(f"Provider oluşturuldu: {provider.business_name}")

            return provider

        except Exception as e:
            print(f"Provider kayıt hatası: {e}")
            # Hata durumunda User'ı sil
            if 'user' in locals():
                user.delete()
            raise e


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        max_length=254,
        label="Kullanıcı Adı",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Kullanıcı adı',
            'autofocus': True,
        })
    )
    password = forms.CharField(
        label="Şifre",
        strip=False,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Şifre',
        })
    )