
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import RideRequest


@receiver(post_save, sender=RideRequest)
def notify_driver_of_ride_request(sender, instance, created, **kwargs):

    if not created:
        return

    if instance.status != "OFFERED":
        return

    driver = instance.driver

    if (
        driver.verification_status != "APPROVED"
        or not driver.is_online
    ):
        return

    booking = instance.booking

    channel_layer = get_channel_layer()

    async_to_sync(channel_layer.group_send)(
        f"driver_{driver.user_id}",
        {
            "type": "ride_request",
            "request_id": instance.id,
            "booking_id": booking.id,
            "pickup": booking.pickup_location,
            "destination": booking.destination,
            "vehicle": booking.ride.get_vehicle_type_display(),
            "fare": str(booking.fare),
            "distance": str(booking.distance_km),
        }
    )
