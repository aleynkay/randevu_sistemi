from django.db import models
from django.contrib.auth.models import User


class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='customer_profile')
    phone = models.CharField(max_length=15, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Müşteri: {self.user.username}"


class ServiceProvider(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='provider_profile')
    business_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(unique=True)
    address = models.TextField()
    city = models.CharField(max_length=50)
    district = models.CharField(max_length=50)
    approved = models.BooleanField(default=False)
    rating_avg = models.FloatField(default=0.0)

    def __str__(self):
        return f"Firma: {self.business_name}"


class Appointment(models.Model):
    provider = models.ForeignKey('ServiceProvider', on_delete=models.CASCADE, related_name='appointments')
    customer = models.ForeignKey('Customer', on_delete=models.SET_NULL, null=True, blank=True, related_name='booked_appointments')
    date = models.DateField()
    time = models.TimeField()
    description = models.TextField(blank=True, null=True)
    is_available = models.BooleanField(default=True)  # Randevu müsait mi?
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.provider.business_name} - {self.date} {self.time}"