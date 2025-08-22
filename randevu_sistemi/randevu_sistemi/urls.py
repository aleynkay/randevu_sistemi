from django.contrib import admin
from django.urls import path
from randevu import views
urlpatterns = [
    path('', views.home, name='home'),
    path('admin/', admin.site.urls),
    path('register/', views.register, name='register'),
    path('login/', views.home, name='login'),
    path('customer-dashboard/', views.customer_dashboard, name='customer_dashboard'),
    path('provider-dashboard/', views.provider_dashboard, name='provider_dashboard'),
    path('logout/', views.logout_view, name='logout'),

    # Hizmet Sağlayıcı (Provider) URL'leri
    path('randevu/ekle/', views.add_appointment, name='add_appointment'),
    path('panel/', views.provider_dashboard, name='provider_dashboard'),  # Dashboard'a yönlendir
    path('randevular/', views.appointment_list, name='appointment_list'),
    path('provider-appointments/', views.provider_appointments, name='provider_appointments'),
    path('settings_provider_profile/', views.settings_provider_profile, name='settings_provider_profile'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('analytics/export-pdf/', views.export_analytics_pdf, name='export_analytics_pdf'),
    path('analytics/export-excel/', views.export_analytics_excel, name='export_analytics_excel'),


    # Müşteri (Customer) Randevu URL'leri

    path('available-appointments/', views.available_appointments, name='available_appointments'),
    path('book-appointment/<int:appointment_id>/', views.book_appointment, name='book_appointment'),
    path('my-appointments/', views.my_appointments, name='my_appointments'),
    path('cancel-appointment/<int:appointment_id>/', views.cancel_appointment, name='cancel_appointment'),
]