from django.db import models
from django.contrib.auth.models import User


class DriverProfile(models.Model):

    VERIFICATION_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='driver_profile'
    )

    license_number = models.CharField(
        max_length=50,
        unique=True
    )

    license_document = models.FileField(
        upload_to='driver_documents/',
        blank=True,
        null=True
    )

    verification_status = models.CharField(
        max_length=20,
        choices=VERIFICATION_CHOICES,
        default='PENDING'
    )

    is_online = models.BooleanField(default=False)

    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


class Vehicle(models.Model):

    VEHICLE_CHOICES = [
        ('BIKE', 'Bike'),
        ('AUTO', 'Auto'),
        ('CAR', 'Car'),
    ]

    driver = models.ForeignKey(
        DriverProfile,
        on_delete=models.CASCADE,
        related_name='vehicles'
    )

    vehicle_type = models.CharField(
        max_length=20,
        choices=VEHICLE_CHOICES
    )

    vehicle_model = models.CharField(max_length=100)

    registration_number = models.CharField(
        max_length=30,
        unique=True
    )

    color = models.CharField(max_length=50)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.registration_number