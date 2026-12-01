
from django.contrib import admin
from .models import Ride, Booking, Review, RideRequest


@admin.register(Ride)
class RideAdmin(admin.ModelAdmin):
    list_display = (
        'ride_name',
        'vehicle_type',
        'base_fare',
        'rate_per_km',
        'is_active',
    )
    list_filter = ('vehicle_type', 'is_active')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'customer',
        'ride',
        'driver',
        'fare',
        'status',
        'booking_date',
    )
    list_filter = ('status', 'ride')
    search_fields = (
        'customer__username',
        'pickup_location',
        'destination',
    )


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        'booking',
        'customer',
        'driver',
        'rating',
        'created_at',
    )


@admin.register(RideRequest)
class RideRequestAdmin(admin.ModelAdmin):
    list_display = (
        'booking',
        'driver',
        'status',
        'created_at',
    )
    list_filter = ('status',)
