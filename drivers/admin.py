
from django.contrib import admin
from .models import DriverProfile, Vehicle


@admin.action(description='Approve selected drivers')
def approve_drivers(modeladmin, request, queryset):
    queryset.update(verification_status='APPROVED')


@admin.action(description='Reject selected drivers')
def reject_drivers(modeladmin, request, queryset):
    queryset.update(verification_status='REJECTED')


@admin.register(DriverProfile)
class DriverProfileAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'license_number',
        'verification_status',
        'is_online',
        'created_at',
    )

    list_filter = ('verification_status', 'is_online')

    search_fields = (
        'user__username',
        'user__email',
        'license_number',
    )

    actions = [approve_drivers, reject_drivers]


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):

    list_display = (
        'driver',
        'vehicle_type',
        'vehicle_model',
        'registration_number',
        'is_active',
    )

    list_filter = ('vehicle_type', 'is_active')

    search_fields = (
        'driver__user__username',
        'registration_number',
    )
