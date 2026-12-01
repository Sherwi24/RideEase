
import time
import requests

from decimal import Decimal
from django.http import JsonResponse
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from drivers.models import DriverProfile
from rides.models import Ride, Booking, RideRequest


# --------------------------------------------------
# LOCATION AND DISTANCE CALCULATION
# --------------------------------------------------

def get_coordinates(location):
    url = "https://nominatim.openstreetmap.org/search"

    headers = {
        'User-Agent': 'RideEaseStudentProject/1.0 (ride-booking-app)'
    }

    response = requests.get(
        url,
        params={
            'q': location,
            'format': 'json',
            'limit': 1,
            'countrycodes': 'in',
        },
        headers=headers,
        timeout=15
    )

    response.raise_for_status()
    results = response.json()

    if not results:
        return None

    return (
        Decimal(results[0]['lat']),
        Decimal(results[0]['lon'])
    )


def calculate_distance(pickup, destination):
    pickup_coordinates = get_coordinates(pickup)

    time.sleep(1)

    destination_coordinates = get_coordinates(destination)

    if not pickup_coordinates or not destination_coordinates:
        raise ValueError(
            'Could not find one of the entered locations. '
            'Please enter more specific locations.'
        )

    pickup_lat, pickup_lon = pickup_coordinates
    destination_lat, destination_lon = destination_coordinates

    route_url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{pickup_lon},{pickup_lat};{destination_lon},{destination_lat}"
    )

    response = requests.get(
        route_url,
        params={'overview': 'false'},
        timeout=20
    )

    response.raise_for_status()
    route_data = response.json()

    if route_data.get('code') != 'Ok' or not route_data.get('routes'):
        raise ValueError('A route could not be found between these locations.')

    distance_km = Decimal(
        str(route_data['routes'][0]['distance'] / 1000)
    ).quantize(Decimal('0.01'))

    return (
        distance_km,
        pickup_lat,
        pickup_lon,
        destination_lat,
        destination_lon
    )


# --------------------------------------------------
# ESTIMATE FARE BEFORE BOOKING
# --------------------------------------------------

@login_required
@role_required('CUSTOMER')
@require_POST
def estimate_fare(request):

    pickup = request.POST.get('pickup_location', '').strip()
    destination = request.POST.get('destination', '').strip()
    vehicle_type = request.POST.get('vehicle', '').strip().upper()

    if not pickup or not destination:
        return JsonResponse({
            'success': False,
            'error': 'Enter both pickup and destination.'
        }, status=400)

    if len(pickup) > 255 or len(destination) > 255:
        return JsonResponse({
            'success': False,
            'error': 'Location names must be under 255 characters.'
        }, status=400)

    if pickup.casefold() == destination.casefold():
        return JsonResponse({
            'success': False,
            'error': 'Pickup and destination cannot be the same.'
        }, status=400)

    if vehicle_type not in ['BIKE', 'AUTO', 'CAR']:
        return JsonResponse({
            'success': False,
            'error': 'Please select a valid vehicle.'
        }, status=400)

    ride = Ride.objects.filter(
        vehicle_type=vehicle_type,
        is_active=True
    ).first()

    if not ride:
        return JsonResponse({
            'success': False,
            'error': 'This ride type is currently unavailable.'
        }, status=400)

    try:
        distance, pickup_lat, pickup_lon, destination_lat, destination_lon = (
            calculate_distance(pickup, destination)
        )

        if distance <= 0:
            raise ValueError('The calculated route distance is invalid.')

    except (requests.RequestException, ValueError) as error:
        return JsonResponse({
            'success': False,
            'error': str(error)
        }, status=400)

    fare = (
        ride.base_fare + ride.rate_per_km * distance
    ).quantize(Decimal('0.01'))

    return JsonResponse({
        'success': True,
        'distance': str(distance),
        'fare': str(fare),
        'vehicle': ride.get_vehicle_type_display()
    })


# --------------------------------------------------
# CREATE CUSTOMER BOOKING
# --------------------------------------------------

@login_required
@role_required('CUSTOMER')
@require_POST
def create_booking(request):

    pickup = request.POST.get('pickup_location', '').strip()
    destination = request.POST.get('destination', '').strip()
    vehicle_type = request.POST.get('vehicle', '').strip().upper()

    if not pickup or not destination:
        messages.error(request, 'Enter both pickup and destination.')
        return redirect('customer_dashboard')

    if len(pickup) > 255 or len(destination) > 255:
        messages.error(request, 'Location names must be under 255 characters.')
        return redirect('customer_dashboard')

    if pickup.casefold() == destination.casefold():
        messages.error(request, 'Pickup and destination cannot be the same.')
        return redirect('customer_dashboard')

    if vehicle_type not in ['BIKE', 'AUTO', 'CAR']:
        messages.error(request, 'Please select a valid vehicle.')
        return redirect('customer_dashboard')

    ride = Ride.objects.filter(
        vehicle_type=vehicle_type,
        is_active=True
    ).first()

    if not ride:
        messages.error(
            request,
            'This ride type is currently unavailable. Please contact support.'
        )
        return redirect('customer_dashboard')

    try:
        (
            distance,
            pickup_lat,
            pickup_lon,
            destination_lat,
            destination_lon
        ) = calculate_distance(pickup, destination)

        if distance <= 0:
            raise ValueError('The calculated route distance is invalid.')

    except (requests.RequestException, ValueError) as error:
        messages.error(request, str(error))
        return redirect('customer_dashboard')

    fare = (
        ride.base_fare + ride.rate_per_km * distance
    ).quantize(Decimal('0.01'))

    with transaction.atomic():

        booking = Booking.objects.create(
            customer=request.user,
            ride=ride,
            pickup_location=pickup,
            destination=destination,
            pickup_latitude=pickup_lat,
            pickup_longitude=pickup_lon,
            destination_latitude=destination_lat,
            destination_longitude=destination_lon,
            distance_km=distance,
            fare=fare,
            status='PENDING'
        )

        available_drivers = DriverProfile.objects.filter(
            verification_status='APPROVED',
            is_online=True,
            vehicles__vehicle_type=vehicle_type,
            vehicles__is_active=True
        ).distinct()

        request_count = 0

        for driver in available_drivers:
            RideRequest.objects.create(
                booking=booking,
                driver=driver,
                status='OFFERED'
            )
            request_count += 1

    if request_count:
        messages.success(
            request,
            f'Ride request #{booking.id} created! '
            f'Estimated distance: {distance} km. '
            f'Estimated fare: ₹{fare}. Waiting for a driver.'
        )
    else:
        messages.warning(
            request,
            f'Ride request #{booking.id} created. '
            'No matching online drivers are available right now.'
        )

    return redirect('customer_dashboard')


# --------------------------------------------------
# DRIVER ONLINE / OFFLINE
# --------------------------------------------------

@login_required
@role_required('DRIVER')
@require_POST
def set_driver_availability(request):

    driver = get_object_or_404(
        DriverProfile,
        user=request.user
    )

    if driver.verification_status != 'APPROVED':
        messages.error(
            request,
            'Your driver account must be approved before going online.'
        )
        return redirect('driver_dashboard')

    online_value = request.POST.get('is_online') == 'true'

    driver.is_online = online_value
    driver.save(update_fields=['is_online'])

    if online_value:

        vehicle_types = list(
            driver.vehicles.filter(
                is_active=True
            ).values_list('vehicle_type', flat=True)
        )

        pending_bookings = Booking.objects.filter(
            status='PENDING',
            driver__isnull=True,
            ride__vehicle_type__in=vehicle_types
        )

        for booking in pending_bookings:
            RideRequest.objects.get_or_create(
                booking=booking,
                driver=driver,
                defaults={'status': 'OFFERED'}
            )

        messages.success(request, 'You are now online.')

    else:
        messages.info(request, 'You are now offline.')

    return redirect('driver_dashboard')


# --------------------------------------------------
# DRIVER ACCEPT REQUEST
# --------------------------------------------------

@login_required
@role_required('DRIVER')
@require_POST
def accept_ride_request(request, request_id):

    driver = get_object_or_404(
        DriverProfile,
        user=request.user
    )

    if not driver.is_online or driver.verification_status != 'APPROVED':
        messages.error(
            request,
            'You must be an approved online driver to accept rides.'
        )
        return redirect('driver_dashboard')

    with transaction.atomic():

        ride_request = get_object_or_404(
            RideRequest.objects.select_for_update(),
            id=request_id,
            driver=driver,
            status='OFFERED'
        )

        booking = Booking.objects.select_for_update().get(
            id=ride_request.booking_id
        )

        if booking.status != 'PENDING' or booking.driver_id is not None:

            ride_request.status = 'EXPIRED'
            ride_request.save(update_fields=['status'])

            messages.error(
                request,
                'This booking has already been accepted by another driver.'
            )

            return redirect('driver_dashboard')

        booking.driver = driver
        booking.status = 'ACCEPTED'
        booking.save(update_fields=['driver', 'status'])

        ride_request.status = 'ACCEPTED'
        ride_request.save(update_fields=['status'])

        RideRequest.objects.filter(
            booking=booking,
            status='OFFERED'
        ).exclude(
            driver=driver
        ).update(status='EXPIRED')

    messages.success(request, 'You have accepted the ride!')

    return redirect('driver_dashboard')


# --------------------------------------------------
# DRIVER REJECT REQUEST
# --------------------------------------------------

@login_required
@role_required('DRIVER')
@require_POST
def reject_ride_request(request, request_id):

    driver = get_object_or_404(
        DriverProfile,
        user=request.user
    )

    ride_request = get_object_or_404(
        RideRequest,
        id=request_id,
        driver=driver,
        status='OFFERED'
    )

    ride_request.status = 'REJECTED'
    ride_request.save(update_fields=['status'])

    messages.info(request, 'Ride request rejected.')

    return redirect('driver_dashboard')


# --------------------------------------------------
# DRIVER UPDATE RIDE STATUS
# --------------------------------------------------

@login_required
@role_required('DRIVER')
@require_POST
def update_ride_status(request, booking_id):

    driver = get_object_or_404(
        DriverProfile,
        user=request.user
    )

    booking = get_object_or_404(
        Booking,
        id=booking_id,
        driver=driver
    )

    new_status = request.POST.get('status')

    allowed_transitions = {
        'ACCEPTED': 'ARRIVING',
        'ARRIVING': 'STARTED',
        'STARTED': 'COMPLETED',
    }

    if allowed_transitions.get(booking.status) != new_status:
        messages.error(request, 'Invalid ride status update.')
        return redirect('driver_dashboard')

    booking.status = new_status

    if new_status == 'COMPLETED':
        booking.completed_at = timezone.now()

    booking.save()

    messages.success(
        request,
        f'Ride status updated to {booking.get_status_display()}.'
    )

    return redirect('driver_dashboard')


# --------------------------------------------------
# CUSTOMER CANCEL BOOKING
# --------------------------------------------------

@login_required
@role_required('CUSTOMER')
@require_POST
def cancel_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )

    if booking.status not in ['PENDING', 'ACCEPTED']:
        messages.error(
            request,
            'This ride can no longer be cancelled.'
        )
        return redirect('customer_dashboard')

    booking.status = 'CANCELLED'
    booking.save(update_fields=['status'])

    booking.driver_requests.filter(
        status='OFFERED'
    ).update(status='EXPIRED')

    messages.success(request, 'Your booking has been cancelled.')

    return redirect('customer_dashboard')
