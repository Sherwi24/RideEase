
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.views.decorators.http import require_POST

from accounts.models import UserProfile
from drivers.models import DriverProfile, Vehicle
from .forms import SignupForm


def signup_view(request):

    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = SignupForm(request.POST, request.FILES)

        if form.is_valid():
            data = form.cleaned_data

            try:
                with transaction.atomic():

                    name_parts = data['full_name'].strip().split(' ', 1)

                    user = User.objects.create_user(
                        username=data['username'],
                        email=data['email'],
                        password=data['password'],
                        first_name=name_parts[0],
                        last_name=name_parts[1] if len(name_parts) > 1 else ''
                    )

                    UserProfile.objects.create(
                        user=user,
                        role=data['role'],
                        phone=data['phone'],
                        profile_image=data.get('profile_image')
                    )

                    if data['role'] == 'DRIVER':

                        driver = DriverProfile.objects.create(
                            user=user,
                            license_number=data['license_number'].strip(),
                            license_document=data.get('license_document')
                        )

                        Vehicle.objects.create(
                            driver=driver,
                            vehicle_type=data['vehicle_type'],
                            vehicle_model=data['vehicle_model'].strip(),
                            registration_number=data['registration_number'].strip().upper(),
                            color=data['color'].strip()
                        )

                messages.success(
                    request,
                    'Your account has been created. Please log in.'
                )
                return redirect('login')

            except Exception as error:
                messages.error(
                    request,
                    'Registration could not be completed. Please try again.'
                )

    else:
        form = SignupForm()

    return render(request, 'signup.html', {'form': form})


def login_view(request):

    if request.user.is_authenticated:
        return redirect_user(request.user)

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:
            login(request, user)
            messages.success(request, 'Welcome to RideEase!')
            return redirect_user(user)

        messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


def redirect_user(user):

    if user.is_superuser or user.is_staff:
        return redirect('admin_dashboard')

    try:
        role = user.profile.role
    except UserProfile.DoesNotExist:
        return redirect('home')

    if role == 'DRIVER':
        return redirect('driver_dashboard')

    if role == 'ADMIN':
        return redirect('admin_dashboard')

    return redirect('customer_dashboard')


@require_POST
def logout_view(request):

    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')
