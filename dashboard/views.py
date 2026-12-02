
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Sum
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import UserProfile
from drivers.models import DriverProfile
from rides.models import Ride, Booking, RideRequest
from support.models import ContactMessage
from blog.models import BlogPost


def home(request):
    rides = Ride.objects.filter(is_active=True)
    return render(request, 'home.html', {'rides': rides})


def about(request):
    return render(request, 'about.html')


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        message = request.POST.get('message', '').strip()

        if not all([name, email, subject, message]):
            messages.error(request, 'Please complete all fields.')
        else:
            ContactMessage.objects.create(
                name=name,
                email=email,
                subject=subject,
                message=message,
                user=request.user if request.user.is_authenticated else None
            )
            messages.success(request, 'Your message was submitted.')

    return render(request, 'contact.html')


@login_required
@role_required('CUSTOMER')
def customer_dashboard(request):
    bookings = Booking.objects.filter(
        customer=request.user
    ).select_related('ride', 'driver__user').order_by('-booking_date')

    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = None

    return render(request, 'customer_dashboard.html', {
        'profile': profile,
        'bookings': bookings[:10],
        'total_bookings': bookings.count(),
        'active_bookings': bookings.filter(
            status__in=['PENDING', 'ACCEPTED', 'ARRIVING', 'STARTED']
        ).count(),
        'completed_bookings': bookings.filter(status='COMPLETED').count(),
    })


@login_required
@role_required('DRIVER')
def driver_dashboard(request):
    driver = get_object_or_404(DriverProfile, user=request.user)

    incoming_requests = RideRequest.objects.filter(
        driver=driver,
        status='OFFERED',
        booking__status='PENDING',
        booking__driver__isnull=True
    ).select_related(
        'booking', 'booking__customer', 'booking__ride'
    ).order_by('-created_at')

    bookings = Booking.objects.filter(
        driver=driver
    ).select_related(
        'customer', 'ride'
    ).order_by('-booking_date')

    booking_contacts = {}

    for booking in bookings:
        profile = UserProfile.objects.filter(
            user=booking.customer
        ).first()

        booking_contacts[booking.id] = {
            'phone': profile.phone if profile else ''
        }

    return render(request, 'driver_dashboard.html', {
        'driver': driver,
        'incoming_requests': incoming_requests,
        'bookings': bookings[:10],
        'booking_contacts': booking_contacts,
        'pending_requests': incoming_requests.count(),
        'completed_rides': bookings.filter(status='COMPLETED').count(),
        'active_rides': bookings.filter(
            status__in=['ACCEPTED', 'ARRIVING', 'STARTED']
        ).count(),
    })


@login_required
@role_required('ADMIN')
def admin_dashboard(request):
    total_users = UserProfile.objects.count()
    total_customers = UserProfile.objects.filter(role='CUSTOMER').count()
    total_drivers = DriverProfile.objects.count()
    approved_drivers = DriverProfile.objects.filter(verification_status='APPROVED').count()
    pending_drivers = DriverProfile.objects.filter(verification_status='PENDING').count()
    total_rides = Ride.objects.count()
    total_bookings = Booking.objects.count()
    completed_bookings = Booking.objects.filter(status='COMPLETED').count()
    pending_bookings = Booking.objects.filter(status='PENDING').count()

    total_revenue = Booking.objects.filter(
        status='COMPLETED'
    ).aggregate(total=Sum('fare'))['total'] or 0

    recent_bookings = Booking.objects.select_related(
        'customer', 'driver', 'ride'
    ).order_by('-booking_date')[:10]

    return render(request, 'admin_dashboard.html', {
        'total_users': total_users,
        'total_customers': total_customers,
        'total_drivers': total_drivers,
        'approved_drivers': approved_drivers,
        'pending_drivers': pending_drivers,
        'total_rides': total_rides,
        'total_bookings': total_bookings,
        'completed_bookings': completed_bookings,
        'pending_bookings': pending_bookings,
        'total_revenue': total_revenue,
        'recent_bookings': recent_bookings,
    })


@login_required
@role_required('ADMIN')
def manage_users(request):
    users = User.objects.filter(
        profile__role='CUSTOMER'
    ).select_related('profile').order_by('-date_joined')

    paginator = Paginator(users, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_management.html', {
        'section': 'users', 'page_obj': page_obj
    })


@login_required
@role_required('ADMIN')
@require_POST
def toggle_user_status(request, user_id):
    user = get_object_or_404(User, id=user_id, profile__role='CUSTOMER')
    user.is_active = not user.is_active
    user.save(update_fields=['is_active'])
    messages.success(request, f'{user.username} account status updated.')
    return redirect('manage_users')


@login_required
@role_required('ADMIN')
def manage_drivers(request):
    drivers = DriverProfile.objects.select_related(
        'user'
    ).prefetch_related('vehicles').order_by('-created_at')

    paginator = Paginator(drivers, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_management.html', {
        'section': 'drivers', 'page_obj': page_obj
    })


@login_required
@role_required('ADMIN')
@require_POST
def update_driver_verification(request, driver_id):
    driver = get_object_or_404(DriverProfile, id=driver_id)
    action = request.POST.get('action')

    if action == 'approve':
        driver.verification_status = 'APPROVED'
        driver.save(update_fields=['verification_status'])
        messages.success(request, f'{driver.user.username} has been approved.')
    elif action == 'reject':
        driver.verification_status = 'REJECTED'
        driver.is_online = False
        driver.save(update_fields=['verification_status', 'is_online'])
        messages.warning(request, f'{driver.user.username} application has been rejected.')
    else:
        messages.error(request, 'Invalid driver action.')

    return redirect('manage_drivers')


@login_required
@role_required('ADMIN')
def manage_rides(request):
    bookings = Booking.objects.select_related(
        'customer', 'driver__user', 'ride'
    ).order_by('-booking_date')

    paginator = Paginator(bookings, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_management.html', {
        'section': 'rides', 'page_obj': page_obj
    })


@login_required
@role_required('ADMIN')
def fare_management(request):
    rides = Ride.objects.all().order_by('vehicle_type')

    if request.method == 'POST':
        ride_id = request.POST.get('ride_id')
        ride = get_object_or_404(Ride, id=ride_id)

        try:
            base_fare = request.POST.get('base_fare', '')
            rate_per_km = request.POST.get('rate_per_km', '')

            if not base_fare or not rate_per_km:
                raise ValueError

            ride.base_fare = base_fare
            ride.rate_per_km = rate_per_km
            ride.save(update_fields=['base_fare', 'rate_per_km'])
            messages.success(request, f'{ride.get_vehicle_type_display()} pricing updated.')
        except (ValueError, TypeError):
            messages.error(request, 'Enter valid fare amounts.')

        return redirect('fare_management')

    return render(request, 'admin_management.html', {
        'section': 'fares', 'rides': rides
    })


@login_required
@role_required('ADMIN')
def manage_messages(request):
    contact_messages = ContactMessage.objects.select_related(
        'user'
    ).order_by('-created_at')

    paginator = Paginator(contact_messages, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_management.html', {
        'section': 'messages', 'page_obj': page_obj
    })


@login_required
@role_required('ADMIN')
@require_POST
def resolve_message(request, message_id):
    contact_message = get_object_or_404(ContactMessage, id=message_id)
    contact_message.is_resolved = not contact_message.is_resolved
    contact_message.save(update_fields=['is_resolved'])
    messages.success(request, 'Message status updated.')
    return redirect('manage_messages')


@login_required
@role_required('ADMIN')
def manage_blog(request):
    posts = BlogPost.objects.select_related(
        'author'
    ).order_by('-created_at')

    paginator = Paginator(posts, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'admin_management.html', {
        'section': 'blog', 'page_obj': page_obj
    })


@login_required
@role_required('ADMIN')
def create_blog_post(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()
        is_published = request.POST.get('is_published') == 'on'
        image = request.FILES.get('image')

        if not title or not content:
            messages.error(request, 'Title and content are required.')
            return redirect('create_blog_post')

        base_slug = slugify(title) or 'blog-post'
        base_slug = base_slug[:200]

        slug = base_slug
        counter = 1

        while BlogPost.objects.filter(slug=slug).exists():
            suffix = f'-{counter}'
            slug = f'{base_slug[:200 - len(suffix)]}{suffix}'
            counter += 1

        BlogPost.objects.create(
            author=request.user,
            title=title,
            slug=slug,
            content=content,
            image=image,
            is_published=is_published
        )

        messages.success(request, 'Blog post created.')
        return redirect('manage_blog')

    return render(request, 'admin_management.html', {
        'section': 'blog_create'
    })


@login_required
@role_required('ADMIN')
def edit_blog_post(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        content = request.POST.get('content', '').strip()

        if not title or not content:
            messages.error(request, 'Title and content are required.')
            return redirect('edit_blog_post', post_id=post.id)

        post.title = title
        post.content = content
        post.is_published = request.POST.get('is_published') == 'on'

        image = request.FILES.get('image')
        if image:
            post.image = image

        base_slug = slugify(title) or 'blog-post'
        base_slug = base_slug[:200]

        slug = base_slug
        counter = 1

        while BlogPost.objects.filter(
            slug=slug
        ).exclude(id=post.id).exists():
            suffix = f'-{counter}'
            slug = f'{base_slug[:200 - len(suffix)]}{suffix}'
            counter += 1

        post.slug = slug
        post.save()

        messages.success(request, 'Blog post updated.')
        return redirect('manage_blog')

    return render(request, 'admin_management.html', {
        'section': 'blog_edit', 'post': post
    })


@login_required
@role_required('ADMIN')
@require_POST
def delete_blog_post(request, post_id):
    post = get_object_or_404(BlogPost, id=post_id)
    post.delete()
    messages.success(request, 'Blog post deleted.')
    return redirect('manage_blog')


def blog_list(request):
    posts = BlogPost.objects.filter(
        is_published=True
    ).order_by('-created_at')

    paginator = Paginator(posts, 6)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'blog_list.html', {
        'posts': page_obj, 'page_obj': page_obj
    })
