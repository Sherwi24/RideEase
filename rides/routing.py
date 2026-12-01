
from django.urls import path
from .consumers import DriverRideConsumer

websocket_urlpatterns = [
    path(
        "ws/driver/requests/",
        DriverRideConsumer.as_asgi(),
        name="driver_ride_requests"
    ),
]
