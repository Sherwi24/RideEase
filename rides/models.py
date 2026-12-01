from django.db import models

# Create your models here.
from django.db import models
from django.contrib.auth.models import User
from drivers.models import DriverProfile


class Ride(models.Model):

    VEHICLE_CHOICES = [
        ('BIKE', 'Bike'),
        ('AUTO', 'Auto'),
        ('CAR', 'Car'),
    ]

    ride_name = models.CharField(max_length=100)

    vehicle_type = models.CharField(
        max_length=20,
        choices=VEHICLE_CHOICES,
        unique=True
    )

    base_fare = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    rate_per_km = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.ride_name


class Booking(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('ACCEPTED', 'Accepted'),
        ('ARRIVING', 'Driver Arriving'),
        ('STARTED', 'Ride Started'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]

    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='customer_bookings'
    )

    driver = models.ForeignKey(
        DriverProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='driver_bookings'
    )

    ride = models.ForeignKey(
        Ride,
        on_delete=models.PROTECT,
        related_name='bookings'
    )

    pickup_location = models.CharField(max_length=255)

    destination = models.CharField(max_length=255)

    pickup_latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    pickup_longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    destination_latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    destination_longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True
    )

    distance_km = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    fare = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    booking_date = models.DateTimeField(auto_now_add=True)

    completed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return f"Booking #{self.id} - {self.customer.username}"
class Review(models.Model):

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name='review'
    )

    customer = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='given_reviews'
    )

    driver = models.ForeignKey(
        DriverProfile,
        on_delete=models.CASCADE,
        related_name='received_reviews'
    )

    rating = models.PositiveSmallIntegerField()

    comment = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review - {self.rating}/5"

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(rating__gte=1, rating__lte=5),
                name='valid_review_rating'
            )
        ]

class RideRequest(models.Model):

    REQUEST_STATUS = [
        ('OFFERED', 'Offered'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
        ('EXPIRED', 'Expired'),
    ]

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name='driver_requests'
    )

    driver = models.ForeignKey(
        DriverProfile,
        on_delete=models.CASCADE,
        related_name='ride_requests'
    )

    status = models.CharField(
        max_length=20,
        choices=REQUEST_STATUS,
        default='OFFERED'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['booking', 'driver'],
                name='unique_driver_booking_request'
            )
        ]

    def __str__(self):
        return f"Booking {self.booking_id} - {self.driver.user.username}"
