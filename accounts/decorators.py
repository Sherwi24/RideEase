
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def role_required(*allowed_roles):

    def decorator(view_func):

        @wraps(view_func)
        def wrapper(request, *args, **kwargs):

            if not request.user.is_authenticated:
                return redirect('login')

            if request.user.is_superuser or request.user.is_staff:
                if 'ADMIN' in allowed_roles:
                    return view_func(request, *args, **kwargs)

            try:
                user_role = request.user.profile.role
            except Exception:
                messages.error(request, 'Your account profile was not found.')
                return redirect('home')

            if user_role not in allowed_roles:
                messages.error(
                    request,
                    'You do not have permission to access that page.'
                )
                return redirect_user_by_role(request.user)

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def redirect_user_by_role(user):

    if user.is_superuser or user.is_staff:
        return redirect('admin_dashboard')

    try:
        role = user.profile.role
    except Exception:
        return redirect('home')

    if role == 'DRIVER':
        return redirect('driver_dashboard')

    if role == 'ADMIN':
        return redirect('admin_dashboard')

    return redirect('customer_dashboard')
