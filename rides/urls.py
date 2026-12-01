
from django.urls import path
from . import views

urlpatterns = [
    path('book/', views.create_booking, name='create_booking'),

    path('estimate-fare/', views.estimate_fare, name='estimate_fare'),

    path(
        'driver/availability/',
        views.set_driver_availability,
        name='set_driver_availability'
    ),

    path(
        'driver/accept/<int:request_id>/',
        views.accept_ride_request,
        name='accept_ride_request'
    ),

    path(
        'driver/reject/<int:request_id>/',
        views.reject_ride_request,
        name='reject_ride_request'
    ),

    path(
        'driver/update-status/<int:booking_id>/',
        views.update_ride_status,
        name='update_ride_status'
    ),

    path(
        'cancel/<int:booking_id>/',
        views.cancel_booking,
        name='cancel_booking'
    ),
]
