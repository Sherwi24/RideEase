import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from rides.models import Booking
from .models import Payment


@login_required
def payment_page(request, booking_id):
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )

    if booking.status != 'COMPLETED':
        messages.error(request, 'Payment is available only after ride completion.')
        return redirect('customer_dashboard')

    payment = Payment.objects.filter(booking=booking).first()

    if payment and payment.payment_status == 'SUCCESS':
        return redirect('payment_success', booking_id=booking.id)

    return render(request, 'payment.html', {
        'booking': booking,
        'payment': payment,
    })


@login_required
@require_POST
def process_payment(request, booking_id):
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )

    if booking.status != 'COMPLETED':
        messages.error(request, 'This ride is not eligible for payment yet.')
        return redirect('customer_dashboard')

    method = request.POST.get('payment_method', '').upper()

    valid_methods = dict(Payment.PAYMENT_METHODS)

    if method not in valid_methods:
        messages.error(request, 'Please select a valid payment method.')
        return redirect('payment_page', booking_id=booking.id)

    with transaction.atomic():
        payment = Payment.objects.filter(booking=booking).first()

        if payment and payment.payment_status == 'SUCCESS':
            return redirect('payment_success', booking_id=booking.id)

        if payment is None:
            payment = Payment.objects.create(
                booking=booking,
                amount=booking.fare,
                payment_method=method,
                payment_status='PENDING'
            )

        payment.amount = booking.fare
        payment.payment_method = method
        payment.payment_status = 'SUCCESS'
        payment.transaction_id = 'RE-' + uuid.uuid4().hex[:12].upper()

        payment.save()

    messages.success(request, 'Your payment was successful!')

    return redirect('payment_success', booking_id=booking.id)


@login_required
def payment_success(request, booking_id):
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        customer=request.user
    )

    payment = get_object_or_404(
        Payment,
        booking=booking,
        payment_status='SUCCESS'
    )

    return render(request, 'payment_success.html', {
        'booking': booking,
        'payment': payment,
    })