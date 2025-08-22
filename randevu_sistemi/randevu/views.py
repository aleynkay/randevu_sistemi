from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.utils import timezone
from django.db import transaction
from .forms import CustomerRegisterForm, ProviderRegisterForm, AppointmentForm
from .models import Customer, ServiceProvider, Appointment
from django.db.models import Q  
from datetime import datetime  
from datetime import timedelta
import re
import json
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views import View



@login_required
def add_appointment(request):
    """Hizmet sağlayıcının yeni randevu slotu eklemesi"""
    try:
        provider = ServiceProvider.objects.get(user=request.user)
    except ServiceProvider.DoesNotExist:
        messages.error(request, 'Hizmet sağlayıcı hesabınız bulunamadı.')
        return redirect('home')

    if request.method == 'POST':
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.provider = provider
            appointment.is_available = True

            # Aynı tarih ve saatte randevu var mı kontrol et
            existing = Appointment.objects.filter(
                provider=provider,
                date=appointment.date,
                time=appointment.time
            ).exists()

            if existing:
                messages.error(request, 'Bu tarih ve saatte zaten bir randevunuz bulunmaktadır.')
            else:
                appointment.save()
                messages.success(request, 'Randevu başarıyla eklendi!')
                return redirect('provider_dashboard')  # ✅ BUNU DEĞİŞTİRDİK
    else:
        form = AppointmentForm()

    return render(request, 'add_appointment.html', {
        'form': form,
        'provider': provider
    })


@login_required
def available_appointments(request):
    """Müşterilerin müsait randevuları görüntülemesi"""
    
    # Kullanıcının müşteri profili var mı kontrol et
    try:
        customer = request.user.customer_profile
    except:
        messages.error(request, 'Randevuları görmek için müşteri hesabınız olmalı.')
        return redirect('home')

    # Bugünün tarihi
    today = timezone.now().date()
    
    # Query parametrelerini al (filtreleme için)
    city_filter = request.GET.get('city', '')
    district_filter = request.GET.get('district', '')
    date_filter = request.GET.get('date', '')
    provider_filter = request.GET.get('provider', '')
    
    # Temel sorgu: Müsait randevular (bugün ve sonrası)
    appointments = Appointment.objects.filter(
        is_available=True,
        date__gte=today,
        provider__approved=True  # Sadece onaylanmış hizmet sağlayıcılar
    ).select_related('provider').order_by('date', 'time')
    
    # Filtreleme işlemleri
    if city_filter:
        appointments = appointments.filter(
            provider__city__icontains=city_filter
        )
    
    if district_filter:
        appointments = appointments.filter(
            provider__district__icontains=district_filter
        )
    
    if date_filter:
        try:
            from datetime import datetime
            filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
            appointments = appointments.filter(date=filter_date)
        except ValueError:
            messages.warning(request, 'Geçersiz tarih formatı!')
    
    if provider_filter:
        appointments = appointments.filter(
            Q(provider__business_name__icontains=provider_filter) |
            Q(provider__user__first_name__icontains=provider_filter) |
            Q(provider__user__last_name__icontains=provider_filter)
        )
    
    # Filtreleme için veriler
    cities = ServiceProvider.objects.filter(
        approved=True
    ).values_list('city', flat=True).distinct().order_by('city')
    
    districts = ServiceProvider.objects.filter(
        approved=True
    ).values_list('district', flat=True).distinct().order_by('district')
    
    providers = ServiceProvider.objects.filter(
        approved=True
    ).order_by('business_name')
    
    context = {
        'appointments': appointments,
        'customer': customer,
        'today': today,
        
        # Filtreleme verileri
        'cities': cities,
        'districts': districts,
        'providers': providers,
        
        # Aktif filtreler
        'city_filter': city_filter,
        'district_filter': district_filter,
        'date_filter': date_filter,
        'provider_filter': provider_filter,
        
        # Sayısal veriler
        'total_count': appointments.count(),
        'available_providers_count': ServiceProvider.objects.filter(approved=True).count(),
    }
    
    return render(request, 'available_appointments.html', context)


@login_required
def appointment_list(request):
    """Hizmet sağlayıcının tüm randevularını listeleme - HTML template ile uyumlu"""
    try:
        provider = ServiceProvider.objects.get(user=request.user)
    except ServiceProvider.DoesNotExist:
        messages.error(request, 'Hizmet sağlayıcı hesabınız bulunamadı.')
        return redirect('home')

    # Bugünün tarihi
    today = timezone.now().date()
    
    # Filtreleme parametreleri - HTML template'e göre güncellenmiş
    status_filter = request.GET.get('status', 'all')  # all, available, booked, completed
    date_from = request.GET.get('date_from', '')      # HTML'de date_from var
    date_to = request.GET.get('date_to', '')          # HTML'de date_to var
    
    # Temel sorgu
    appointments = Appointment.objects.filter(
        provider=provider
    ).select_related('customer__user')
    
    # Status filtresi
    if status_filter == 'available':
        appointments = appointments.filter(is_available=True, date__gte=today)
    elif status_filter == 'booked':
        appointments = appointments.filter(is_available=False, date__gte=today)
    elif status_filter == 'completed':
        appointments = appointments.filter(is_available=False, date__lt=today)
    
    # Tarih aralığı filtresi
    if date_from:
        try:
            from datetime import datetime
            start_date = datetime.strptime(date_from, '%Y-%m-%d').date()
            appointments = appointments.filter(date__gte=start_date)
        except ValueError:
            messages.warning(request, 'Geçersiz başlangıç tarihi formatı!')
    
    if date_to:
        try:
            from datetime import datetime
            end_date = datetime.strptime(date_to, '%Y-%m-%d').date()
            appointments = appointments.filter(date__lte=end_date)
        except ValueError:
            messages.warning(request, 'Geçersiz bitiş tarihi formatı!')
    
    # Sıralama - tarih ve saate göre
    appointments = appointments.order_by('date', 'time')
    
    context = {
        'provider': provider,
        'appointments': appointments,
        'today': today,
        
        # Filtre durumları - template'e göre
        'status_filter': status_filter,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'appointment_list.html', context)


@login_required
def book_appointment(request, appointment_id):
    """Müşterinin randevu alması - DÜZELTİLMİŞ"""
    appointment = get_object_or_404(
        Appointment,
        id=appointment_id,
        is_available=True,
        date__gte=timezone.now().date()
    )

    # Kullanıcının müşteri profili var mı kontrol et
    try:
        customer = request.user.customer_profile
    except:
        messages.error(request, 'Randevu almak için müşteri hesabınız olmalı.')
        return redirect('available_appointments')

    if request.method == 'POST':
        # Randevuyu müşteriye ata
        with transaction.atomic():
            # Randevu hala müsait mi tekrar kontrol et
            fresh_appointment = Appointment.objects.select_for_update().get(
                id=appointment_id,
                is_available=True
            )

            fresh_appointment.customer = customer
            fresh_appointment.is_available = False
            fresh_appointment.save()

        messages.success(request,
                         f'{appointment.provider.business_name} firmasından {appointment.date} {appointment.time} tarihli randevunuz alındı!')
        return redirect('my_appointments')

    return render(request, 'book_appointment.html', {
        'appointment': appointment
    })


@login_required
def my_appointments(request):
    """Müşterinin aldığı randevuları görüntülemesi"""
    try:
        customer = request.user.customer_profile
        appointments = customer.booked_appointments.all().select_related('provider').order_by('-date', '-time')
    except:
        appointments = []
        messages.info(request, 'Müşteri hesabınız bulunamadı.')

    return render(request, 'my_appointments.html', {
        'appointments': appointments
    })


@login_required
def cancel_appointment(request, appointment_id):
    """Müşterinin randevusunu iptal etmesi"""
    try:
        customer = request.user.customer_profile
        appointment = get_object_or_404(
            Appointment,
            id=appointment_id,
            customer=customer,
            date__gte=timezone.now().date()
        )

        if request.method == 'POST':
            appointment.customer = None
            appointment.is_available = True
            appointment.save()

            messages.success(request, 'Randevunuz başarıyla iptal edildi.')
            return redirect('my_appointments')

        return render(request, 'cancel_appointment.html', {
            'appointment': appointment
        })

    except:
        messages.error(request, 'Müşteri hesabınız bulunamadı.')
        return redirect('my_appointments')


@login_required
def provider_appointments(request):
    """Firma sahibinin randevularını görüntülemesi"""
    try:
        provider = request.user.provider_profile
        appointments = provider.appointments.all().select_related('customer__user').order_by('-date', '-time')
    except:
        appointments = []
        messages.error(request, 'Hizmet sağlayıcı hesabınız bulunamadı.')

    return render(request, 'provider_appointments.html', {
        'appointments': appointments
    })


# KAYIT FONKSİYONU - DÜZELTİLMİŞ
def register(request):
    """Kullanıcı kaydı - müşteri veya hizmet sağlayıcı"""
    if request.method == 'POST':
        user_type = request.POST.get('user_type')


        if user_type == 'customer':
            form = CustomerRegisterForm(request.POST)
            if form.is_valid():
                try:
                    customer = form.save()
                    messages.success(request, 'Müşteri kaydı başarıyla tamamlandı!')
                    print(f"Müşteri kaydedildi: {customer.user.username}")
                    return redirect('home')
                except Exception as e:
                    print(f"Müşteri kayıt hatası: {e}")
                    messages.error(request, f'Kayıt sırasında hata oluştu: {str(e)}')
            else:
                print(f"Form hataları: {form.errors}")

        elif user_type == 'provider':
            form = ProviderRegisterForm(request.POST)
            if form.is_valid():
                try:
                    provider = form.save()
                    messages.success(request, 'Hizmet sağlayıcı kaydı başarıyla tamamlandı!')
                    print(f"Hizmet sağlayıcı kaydedildi: {provider.business_name}")
                    return redirect('home')
                except Exception as e:
                    print(f"Hizmet sağlayıcı kayıt hatası: {e}")
                    messages.error(request, f'Kayıt sırasında hata oluştu: {str(e)}')
            else:
                print(f"Form hataları: {form.errors}")

        # Hata durumunda formları tekrar göster
        customer_form = CustomerRegisterForm() if user_type != 'customer' else form
        provider_form = ProviderRegisterForm() if user_type != 'provider' else form

        return render(request, 'registration/register.html', {
            'customer_form': customer_form,
            'provider_form': provider_form,
            'user_type': user_type
        })

    # GET request
    return render(request, 'registration/register.html', {
        'customer_form': CustomerRegisterForm(),
        'provider_form': ProviderRegisterForm(),
        'user_type': 'customer'
    })



def home(request):
    """Ana sayfa ve giriş"""
    if request.user.is_authenticated:
        try:
            customer = Customer.objects.get(user=request.user)
            return redirect('customer_dashboard')
        except Customer.DoesNotExist:
            try:
                provider = ServiceProvider.objects.get(user=request.user)
                return redirect('provider_dashboard')
            except ServiceProvider.DoesNotExist:
                pass

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(username=username, password=password)
        if user is not None:
            login(request, user)

            try:
                customer = Customer.objects.get(user=user)
                messages.success(request, f'Hoş geldiniz {customer.user.username}!')
                return redirect('customer_dashboard')
            except Customer.DoesNotExist:
                try:
                    provider = ServiceProvider.objects.get(user=user)
                    messages.success(request, f'Hoş geldiniz {provider.business_name}!')
                    return redirect('provider_dashboard')
                except ServiceProvider.DoesNotExist:
                    messages.warning(request, 'Giriş başarılı! Ancak profil bilgileriniz eksik.')
        else:
            messages.error(request, 'Kullanıcı adı veya şifre hatalı!')

    return render(request, 'home.html')

@login_required
def customer_dashboard(request):
    """Müşteri paneli - Geliştirilmiş versiyon"""
    try:
        customer = Customer.objects.get(user=request.user)
        
        # Bugünün tarihi
        today = timezone.now().date()
        
        # Müşterinin tüm randevuları
        all_appointments = customer.booked_appointments.all().select_related('provider')
        
        # Son 5 randevuyu göster (dashboard için)
        recent_appointments = all_appointments.order_by('-date', '-time')[:5]
        
        # İstatistikler için veriler
        # 1. Yaklaşan randevular (bugün dahil gelecek randevular)
        upcoming_appointments = all_appointments.filter(date__gte=today)
        upcoming_appointments_count = upcoming_appointments.count()
        
        # 2. Toplam randevu sayısı
        total_appointments_count = all_appointments.count()
        
        # 3. Tamamlanan randevular (geçmiş randevular)
        completed_appointments = all_appointments.filter(date__lt=today)
        completed_appointments_count = completed_appointments.count()
        
        # 4. Aktif hizmet sağlayıcı sayısı (onaylanmış)
        available_providers_count = ServiceProvider.objects.filter(approved=True).count()
        
        return render(request, 'customer_dashboard.html', {
            'customer': customer,
            'recent_appointments': recent_appointments,
            'today': today,
            
            # İstatistikler
            'upcoming_appointments_count': upcoming_appointments_count,
            'total_appointments_count': total_appointments_count,
            'completed_appointments_count': completed_appointments_count,
            'available_providers_count': available_providers_count,
        })
        
    except Customer.DoesNotExist:
        messages.error(request, 'Müşteri profili bulunamadı!')
        return redirect('home')

from django.utils import timezone
from datetime import timedelta

@login_required
def provider_dashboard(request):
    """Hizmet sağlayıcı paneli"""
    try:
        provider = ServiceProvider.objects.get(user=request.user)

        # Bugünün tarihi
        today = timezone.now().date()
        
        # Bu haftanın başlangıcı (Pazartesi)
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)

        # İstatistik hesaplamaları
        # Bugünkü randevular (müşterisi olan)
        today_appointments_count = provider.appointments.filter(
            date=today,
            is_available=False  # Müşterisi olan randevular
        ).count()

        # Bu haftaki randevular (müşterisi olan)
        week_appointments_count = provider.appointments.filter(
            date__range=[week_start, week_end],
            is_available=False
        ).count()

        # Müsait slotlar (henüz müşteri almamış, randevu bekleyen)
        pending_appointments_count = provider.appointments.filter(
            is_available=True,
            date__gte=today
        ).count()

        # Tamamlanan randevular (geçmiş tarihli ve müşterisi olan)
        completed_appointments_count = provider.appointments.filter(
            is_available=False,
            date__lt=today
        ).count()

        # Yaklaşan randevuları gösterelim
        upcoming_appointments = provider.appointments.filter(
            is_available=False,
            date__gte=today
        ).select_related('customer__user').order_by('date', 'time')[:5]

        return render(request, 'provider_dashboard.html', {
            'provider': provider,
            'upcoming_appointments': upcoming_appointments,
            'today_appointments_count': today_appointments_count,
            'week_appointments_count': week_appointments_count,
            'pending_appointments_count': pending_appointments_count,
            'completed_appointments_count': completed_appointments_count,
        })
    except ServiceProvider.DoesNotExist:
        messages.error(request, 'Hizmet sağlayıcı profili bulunamadı!')
        return redirect('home')

def logout_view(request):
    """Çıkış yapma"""
    logout(request)
    messages.success(request, 'Başarıyla çıkış yaptınız!')
    return redirect('home')





@login_required
def settings_provider_profile(request):
    """
    Service Provider profil ayarları sayfası - Şifre değişikliği ile
    """
    try:
        provider = get_object_or_404(ServiceProvider, user=request.user)
    except ServiceProvider.DoesNotExist:
        messages.error(request, 'Hizmet sağlayıcı profili bulunamadı.')
        return redirect('home')
    
    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Form verilerini al
                business_name = request.POST.get('business_name', '').strip()
                email = request.POST.get('email', '').strip()
                phone = request.POST.get('phone', '').strip()
                username = request.POST.get('username', '').strip()
                city = request.POST.get('city', '').strip()
                district = request.POST.get('district', '').strip()
                address = request.POST.get('address', '').strip()
                
                # Şifre değişikliği alanları
                current_password = request.POST.get('current_password', '').strip()
                new_password = request.POST.get('new_password', '').strip()
                confirm_password = request.POST.get('confirm_password', '').strip()
                
                # Validasyon kontrolleri
                errors = []
                
                # Temel bilgi validasyonları
                if not business_name:
                    errors.append('İşletme adı gereklidir.')
                
                if not email:
                    errors.append('E-posta adresi gereklidir.')
                elif not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
                    errors.append('Geçerli bir e-posta adresi girin.')
                if not username:
                    errors.append('Kullanıcı adı gereklidir.')
                elif len(username) < 3:
                    errors.append('Kullanıcı adı en az 3 karakter olmalıdır.')
                
                if not city:
                    errors.append('Şehir bilgisi gereklidir.')
                
                if not district:
                    errors.append('İlçe bilgisi gereklidir.')
                
                if not address:
                    errors.append('Adres bilgisi gereklidir.')
                
                # E-posta benzersizlik kontrolü (kendi e-postası hariç)
                if ServiceProvider.objects.exclude(id=provider.id).filter(email=email).exists():
                    errors.append('Bu e-posta adresi başka bir hesap tarafından kullanılmaktadır.')
                
                # Kullanıcı adı benzersizlik kontrolü (kendi kullanıcı adı hariç)
                if User.objects.exclude(id=request.user.id).filter(username=username).exists():
                    errors.append('Bu kullanıcı adı başka bir hesap tarafından kullanılmaktadır.')
                
                # Şifre değişikliği validasyonları (eğer herhangi bir şifre alanı doldurulmuşsa)
                password_change_requested = any([current_password, new_password, confirm_password])
                
                if password_change_requested:
                    if not current_password:
                        errors.append('Şifre değiştirmek için mevcut şifrenizi girmelisiniz.')
                    elif not request.user.check_password(current_password):
                        errors.append('Mevcut şifreniz yanlış.')
                    
                    if not new_password:
                        errors.append('Yeni şifrenizi girmelisiniz.')
                    elif len(new_password) < 6:
                        errors.append('Yeni şifre en az 6 karakter olmalıdır.')
                    
                    if not confirm_password:
                        errors.append('Yeni şifrenizi tekrar girmelisiniz.')
                    elif new_password != confirm_password:
                        errors.append('Yeni şifreler eşleşmiyor.')
                
                if errors:
                    for error in errors:
                        messages.error(request, error)
                    return render(request, 'settings_provider_profile.html', {'provider': provider})
                
                # Başarılı validasyon sonrası güncellemeleri yap
                
                # User modelini güncelle
                user = request.user
                user.username = username
                user.email = email
                user.save()
                
                # ServiceProvider modelini güncelle
                provider.business_name = business_name
                provider.email = email
                provider.phone = phone
                provider.city = city
                provider.district = district
                provider.address = address
                provider.save()
                
                # Şifre değişikliği varsa uygula
                if password_change_requested and new_password:
                    user.set_password(new_password)
                    user.save()
                    
                    # Şifre değiştirildiğinde kullanıcıyı yeniden giriş yaptır
                    messages.success(request, 'Profil bilgileriniz ve şifreniz başarıyla güncellendi! Lütfen tekrar giriş yapın.')
                    logout(request)
                    return redirect('home')
                else:
                    messages.success(request, 'Profil bilgileriniz başarıyla güncellendi!')
                
                return redirect('settings_provider_profile')
                
        except Exception as e:
            messages.error(request, f'Bir hata oluştu: {str(e)}')
            return render(request, 'settings_provider_profile.html', {'provider': provider})
    
    # GET request için template'i render et
    return render(request, 'settings_provider_profile.html', {
        'provider': provider,
    })


@login_required
def analytics_view(request):
    # Provider'ı güvenli şekilde al
    provider = get_object_or_404(ServiceProvider, user=request.user)
    
    # Temel istatistikler
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    year_ago = today - timedelta(days=365)
    
    # Randevu istatistikleri
    all_appointments = provider.appointments.all()
    
    stats = {
        'total_appointments': all_appointments.count(),
        'completed_appointments': all_appointments.filter(customer__isnull=False).count(),
        'available_slots': all_appointments.filter(customer__isnull=True).count(),
        'today_appointments': all_appointments.filter(date=today).count(),
        'week_appointments': all_appointments.filter(date__gte=week_ago).count(),
        'month_appointments': all_appointments.filter(date__gte=month_ago).count(),
    }
    
    # Aylık trend verileri (son 12 ay)
    monthly_data = []
    for i in range(12):
        month_start = today.replace(day=1) - timedelta(days=30*i)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        month_appointments = all_appointments.filter(
            date__gte=month_start,
            date__lte=month_end,
            customer__isnull=False
        ).count()
        
        monthly_data.append({
            'month': month_start.strftime('%B %Y'),
            'appointments': month_appointments
        })
    
    monthly_data.reverse()
    
    # Günlük trend (son 30 gün)
    daily_data = []
    for i in range(30):
        date = today - timedelta(days=i)
        daily_appointments = all_appointments.filter(
            date=date,
            customer__isnull=False
        ).count()
        
        daily_data.append({
            'date': date.strftime('%d/%m'),
            'appointments': daily_appointments
        })
    
    daily_data.reverse()
    
    # En yoğun saatler
    hourly_stats = {}
    for appointment in all_appointments.filter(customer__isnull=False):
        hour = appointment.time.hour
        hourly_stats[hour] = hourly_stats.get(hour, 0) + 1
    
    # Haftalık dağılım
    weekly_stats = {}
    weekdays = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar']
    for appointment in all_appointments.filter(customer__isnull=False):
        weekday = weekdays[appointment.date.weekday()]
        weekly_stats[weekday] = weekly_stats.get(weekday, 0) + 1
    
    context = {
        'provider': provider,
        'stats': stats,
        'monthly_data': json.dumps(monthly_data),
        'daily_data': json.dumps(daily_data),
        'hourly_stats': dict(sorted(hourly_stats.items())),
        'weekly_stats': weekly_stats,
    }
    
    return render(request, 'analytics.html', context)


from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.lib.colors import HexColor
import io
from django.http import HttpResponse
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
def export_analytics_pdf(request):
    # Provider'ı güvenli şekilde al
    provider = get_object_or_404(ServiceProvider, user=request.user)
    
    # Response objesi oluştur
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="analiz_raporu_{provider.business_name}_{timezone.now().strftime("%Y_%m_%d")}.pdf"'
    
    # PDF buffer
    buffer = io.BytesIO()
    
    # PDF dokümanı oluştur
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72,
                           topMargin=72, bottomMargin=18)
    
    # Stilleri al
    styles = getSampleStyleSheet()
    
    # Özel stiller tanımla
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        textColor=HexColor('#667eea'),
        alignment=1  # Center
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        spaceAfter=12,
        textColor=HexColor('#333333')
    )
    
    # Story listesi (PDF içeriği)
    story = []
    
    # Başlık
    title = Paragraph(f"{provider.business_name} - Is Analizi Raporu", title_style)
    story.append(title)
    
    # Tarih
    date_text = Paragraph(f"Rapor Tarihi: {timezone.now().strftime('%d.%m.%Y %H:%M')}", styles['Normal'])
    story.append(date_text)
    story.append(Spacer(1, 20))
    
    # İstatistikleri hesapla (analytics_view'den aynı kod)
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    all_appointments = provider.appointments.all()
    
    stats = {
        'total_appointments': all_appointments.count(),
        'completed_appointments': all_appointments.filter(customer__isnull=False).count(),
        'available_slots': all_appointments.filter(customer__isnull=True).count(),
        'today_appointments': all_appointments.filter(date=today).count(),
        'week_appointments': all_appointments.filter(date__gte=week_ago).count(),
        'month_appointments': all_appointments.filter(date__gte=month_ago).count(),
    }
    
    # Genel İstatistikler Tablosu
    story.append(Paragraph("Genel Istatistikler", heading_style))
    
    stats_data = [
        ['Metrik', 'Değer'],
        ['Toplam Randevu Slotu', str(stats['total_appointments'])],
        ['Tamamlanan Randevular', str(stats['completed_appointments'])],
        ['Müsait Slotlar', str(stats['available_slots'])],
        ['Bugünkü Randevular', str(stats['today_appointments'])],
        ['Bu Hafta', str(stats['week_appointments'])],
        ['Bu Ay', str(stats['month_appointments'])],
    ]
    
    if stats['total_appointments'] > 0:
        doluluk_orani = (stats['completed_appointments'] / stats['total_appointments']) * 100
        stats_data.append(['Doluluk Orani', f"{doluluk_orani:.1f}%"])
    
    stats_table = Table(stats_data, colWidths=[3*inch, 1.5*inch])
    stats_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#667eea')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(stats_table)
    story.append(Spacer(1, 30))
    
    # En yoğun saatler
    story.append(Paragraph("En Yogun Saatler", heading_style))
    
    hourly_stats = {}
    for appointment in all_appointments.filter(customer__isnull=False):
        hour = appointment.time.hour
        hourly_stats[hour] = hourly_stats.get(hour, 0) + 1
    
    if hourly_stats:
        hourly_data = [['Saat Araligi', 'Randevu Sayisi']]
        for hour in sorted(hourly_stats.keys()):
            time_range = f"{hour:02d}:00 - {hour+1:02d}:00"
            hourly_data.append([time_range, str(hourly_stats[hour])])
        
        hourly_table = Table(hourly_data, colWidths=[2.5*inch, 2*inch])
        hourly_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#28a745')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightgrey),
            ('ALTERNATEROWCOLOR', (0, 1), (-1, -1), [colors.lightgrey, colors.white]),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(hourly_table)
    else:
        story.append(Paragraph("Henüz saat bazinda veri bulunmuyor.", styles['Normal']))
    
    story.append(Spacer(1, 30))
    
    # Haftalık dağılım
    story.append(Paragraph("Haftalik Dagilim", heading_style))
    
    weekly_stats = {}
    weekdays = ['Pazartesi', 'Sali', 'Carsamba', 'Persembe', 'Cuma', 'Cumartesi', 'Pazar']
    for appointment in all_appointments.filter(customer__isnull=False):
        weekday = weekdays[appointment.date.weekday()]
        weekly_stats[weekday] = weekly_stats.get(weekday, 0) + 1
    
    if weekly_stats:
        weekly_data = [['Gün', 'Randevu Sayisi']]
        for day in weekdays:
            count = weekly_stats.get(day, 0)
            weekly_data.append([day, str(count)])
        
        weekly_table = Table(weekly_data, colWidths=[2.5*inch, 2*inch])
        weekly_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#ffc107')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 11),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.lightblue),
            ('ALTERNATEROWCOLOR', (0, 1), (-1, -1), [colors.lightblue, colors.white]),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(weekly_table)
    else:
        story.append(Paragraph("Henüz haftalik veri bulunmuyor.", styles['Normal']))
    
    story.append(Spacer(1, 30))
    
    # Rapor notu
    note_style = ParagraphStyle(
        'Note',
        parent=styles['Normal'],
        fontSize=10,
        textColor=HexColor('#666666'),
        leftIndent=20,
        rightIndent=20
    )
    
    note_text = """
    <b>Not:</b> Bu rapor otomatik olarak olusturulmustur. 
    Veriler mevcut randevu kayitlarina dayanmaktadir. 
    Daha detayli analiz için web panelini kullanabilirsiniz.
    """
    
    story.append(Paragraph(note_text, note_style))
    
    # PDF'i oluştur
    doc.build(story)
    
    # Buffer'dan veriyi al
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    
    return response

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

@login_required
def export_analytics_excel(request):
    # Provider'ı güvenli şekilde al
    provider = get_object_or_404(ServiceProvider, user=request.user)
    
    # Response objesi oluştur
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="analiz_raporu_{provider.business_name}_{timezone.now().strftime("%Y_%m_%d")}.xlsx"'
    
    # Workbook oluştur
    wb = Workbook()
    ws = wb.active
    ws.title = "İş Analizi"
    
    # Stiller
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="667eea", end_color="667eea", fill_type="solid")
    title_font = Font(bold=True, size=16)
    
    # Başlık
    ws['A1'] = f"{provider.business_name} - İş Analizi Raporu"
    ws['A1'].font = title_font
    ws['A2'] = f"Rapor Tarihi: {timezone.now().strftime('%d.%m.%Y %H:%M')}"
    
    # İstatistikleri hesapla
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    all_appointments = provider.appointments.all()
    
    stats = {
        'total_appointments': all_appointments.count(),
        'completed_appointments': all_appointments.filter(customer__isnull=False).count(),
        'available_slots': all_appointments.filter(customer__isnull=True).count(),
        'today_appointments': all_appointments.filter(date=today).count(),
        'week_appointments': all_appointments.filter(date__gte=week_ago).count(),
        'month_appointments': all_appointments.filter(date__gte=month_ago).count(),
    }
    
    # Genel İstatistikler
    row = 4
    ws[f'A{row}'] = "Genel İstatistikler"
    ws[f'A{row}'].font = Font(bold=True, size=14)
    row += 1
    
    ws[f'A{row}'] = "Metrik"
    ws[f'B{row}'] = "Değer"
    ws[f'A{row}'].font = header_font
    ws[f'B{row}'].font = header_font
    ws[f'A{row}'].fill = header_fill
    ws[f'B{row}'].fill = header_fill
    row += 1
    
    stats_data = [
        ('Toplam Randevu Slotu', stats['total_appointments']),
        ('Tamamlanan Randevular', stats['completed_appointments']),
        ('Müsait Slotlar', stats['available_slots']),
        ('Bugünkü Randevular', stats['today_appointments']),
        ('Bu Hafta', stats['week_appointments']),
        ('Bu Ay', stats['month_appointments']),
    ]
    
    if stats['total_appointments'] > 0:
        doluluk_orani = (stats['completed_appointments'] / stats['total_appointments']) * 100
        stats_data.append(('Doluluk Oranı', f"{doluluk_orani:.1f}%"))
    
    for metric, value in stats_data:
        ws[f'A{row}'] = metric
        ws[f'B{row}'] = value
        row += 1
    
    # En yoğun saatler
    row += 2
    ws[f'A{row}'] = "En Yoğun Saatler"
    ws[f'A{row}'].font = Font(bold=True, size=14)
    row += 1
    
    ws[f'A{row}'] = "Saat Aralığı"
    ws[f'B{row}'] = "Randevu Sayısı"
    ws[f'A{row}'].font = header_font
    ws[f'B{row}'].font = header_font
    ws[f'A{row}'].fill = header_fill
    ws[f'B{row}'].fill = header_fill
    row += 1
    
    hourly_stats = {}
    for appointment in all_appointments.filter(customer__isnull=False):
        hour = appointment.time.hour
        hourly_stats[hour] = hourly_stats.get(hour, 0) + 1
    
    if hourly_stats:
        for hour in sorted(hourly_stats.keys()):
            time_range = f"{hour:02d}:00 - {hour+1:02d}:00"
            ws[f'A{row}'] = time_range
            ws[f'B{row}'] = hourly_stats[hour]
            row += 1
    else:
        ws[f'A{row}'] = "Henüz saat bazında veri bulunmuyor."
        row += 1
    
    # Haftalık dağılım
    row += 2
    ws[f'A{row}'] = "Haftalık Dağılım"
    ws[f'A{row}'].font = Font(bold=True, size=14)
    row += 1
    
    ws[f'A{row}'] = "Gün"
    ws[f'B{row}'] = "Randevu Sayısı"
    ws[f'A{row}'].font = header_font
    ws[f'B{row}'].font = header_font
    ws[f'A{row}'].fill = header_fill
    ws[f'B{row}'].fill = header_fill
    row += 1
    
    weekly_stats = {}
    weekdays = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar']
    for appointment in all_appointments.filter(customer__isnull=False):
        weekday = weekdays[appointment.date.weekday()]
        weekly_stats[weekday] = weekly_stats.get(weekday, 0) + 1
    
    if weekly_stats:
        for day in weekdays:
            count = weekly_stats.get(day, 0)
            ws[f'A{row}'] = day
            ws[f'B{row}'] = count
            row += 1
    else:
        ws[f'A{row}'] = "Henüz haftalık veri bulunmuyor."
        row += 1
    
    # Sütun genişliklerini ayarla
    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 15
    
    # Excel dosyasını kaydet
    wb.save(response)
    
    return response
