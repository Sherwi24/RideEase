
from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),

    path('customer-dashboard/', views.customer_dashboard, name='customer_dashboard'),
    path('driver-dashboard/', views.driver_dashboard, name='driver_dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),

    # Admin management
    path('admin-dashboard/users/', views.manage_users, name='manage_users'),
    path('admin-dashboard/users/toggle/<int:user_id>/', views.toggle_user_status, name='toggle_user_status'),

    path('admin-dashboard/drivers/', views.manage_drivers, name='manage_drivers'),
    path('admin-dashboard/drivers/verify/<int:driver_id>/', views.update_driver_verification, name='update_driver_verification'),

    path('admin-dashboard/rides/', views.manage_rides, name='manage_rides'),

    path('admin-dashboard/fares/', views.fare_management, name='fare_management'),

    path('admin-dashboard/messages/', views.manage_messages, name='manage_messages'),
    path('admin-dashboard/messages/resolve/<int:message_id>/', views.resolve_message, name='resolve_message'),

    path('admin-dashboard/blog/', views.manage_blog, name='manage_blog'),
    path('admin-dashboard/blog/create/', views.create_blog_post, name='create_blog_post'),
    path('admin-dashboard/blog/edit/<int:post_id>/', views.edit_blog_post, name='edit_blog_post'),
    path('admin-dashboard/blog/delete/<int:post_id>/', views.delete_blog_post, name='delete_blog_post'),

    path('blog/', views.blog_list, name='blog_list'),
]
