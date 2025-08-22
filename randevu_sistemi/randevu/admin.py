from django.contrib import admin
from .models import Customer, ServiceProvider, Appointment

# Önce mevcut kayıtları kaldır (eğer varsa)
try:
    admin.site.unregister(ServiceProvider)
    admin.site.unregister(Appointment)
    admin.site.unregister(Customer)
except admin.sites.NotRegistered:
    pass


@admin.register(ServiceProvider)
class ServiceProviderAdmin(admin.ModelAdmin):
    list_display = ['business_name', 'user', 'approved', 'city', 'district', 'email']
    list_filter = ['approved', 'city']
    list_editable = ['approved']
    search_fields = ['business_name', 'user__username', 'email']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ['provider', 'date', 'time', 'is_available', 'customer', 'created_at']
    list_filter = ['is_available', 'date', 'provider__approved', 'provider']
    search_fields = ['provider__business_name', 'customer__user__username']
    date_hierarchy = 'date'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('provider', 'customer__user')


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'created_at']
    search_fields = ['user__username', 'phone']

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')
