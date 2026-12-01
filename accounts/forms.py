
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import UserProfile
from drivers.models import DriverProfile, Vehicle


class SignupForm(forms.Form):

    full_name = forms.CharField(max_length=150)
    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=15)

    role = forms.ChoiceField(
        choices=[
            ('CUSTOMER', 'Customer'),
            ('DRIVER', 'Driver'),
        ]
    )

    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    profile_image = forms.ImageField(required=False)

    # Driving licence details
    license_number = forms.CharField(required=False, max_length=50)
    license_document = forms.FileField(required=False)

    # Vehicle details
    vehicle_type = forms.ChoiceField(
        choices=Vehicle.VEHICLE_CHOICES,
        required=False
    )

    vehicle_model = forms.CharField(required=False, max_length=100)
    registration_number = forms.CharField(required=False, max_length=30)
    color = forms.CharField(required=False, max_length=50)

    def clean_username(self):
        username = self.cleaned_data['username'].strip()

        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('This username is already taken.')

        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError('An account with this email already exists.')

        return email

    def clean_phone(self):
        phone = self.cleaned_data['phone'].strip()

        if UserProfile.objects.filter(phone=phone).exists():
            raise ValidationError('This phone number is already registered.')

        return phone

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')
        role = cleaned_data.get('role')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Passwords do not match.')

        if password:
            try:
                validate_password(password)
            except ValidationError as error:
                self.add_error('password', error)

        if role == 'DRIVER':

            license_number = cleaned_data.get('license_number')
            vehicle_type = cleaned_data.get('vehicle_type')
            vehicle_model = cleaned_data.get('vehicle_model')
            registration_number = cleaned_data.get('registration_number')
            color = cleaned_data.get('color')

            if not license_number:
                self.add_error(
                    'license_number',
                    'Driving licence number is required.'
                )
            elif DriverProfile.objects.filter(
                license_number__iexact=license_number.strip()
            ).exists():
                self.add_error(
                    'license_number',
                    'This licence number is already registered.'
                )

            if not vehicle_type:
                self.add_error('vehicle_type', 'Select your vehicle type.')

            if not vehicle_model:
                self.add_error('vehicle_model', 'Enter your vehicle model.')

            if not registration_number:
                self.add_error(
                    'registration_number',
                    'Vehicle registration number is required.'
                )
            elif Vehicle.objects.filter(
                registration_number__iexact=registration_number.strip()
            ).exists():
                self.add_error(
                    'registration_number',
                    'This vehicle is already registered.'
                )

            if not color:
                self.add_error('color', 'Enter your vehicle colour.')

        return cleaned_data
