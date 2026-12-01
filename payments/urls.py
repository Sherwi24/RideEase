from django.urls import path
from . import views

urlpatterns = [
    path('<int:booking_id>/', views.payment_page, name='payment_page'),
    path(
        '<int:booking_id>/process/',
        views.process_payment,
        name='process_payment'
    ),
    path(
        '<int:booking_id>/success/',
        views.payment_success,
        name='payment_success'
    ),
]