"""
Core app URL configuration with API versioning support.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from . import dashboard_views

router = DefaultRouter()
router.register(r'categories', views.ServiceCategoryViewSet, basename='category')
router.register(r'locations', views.LocationViewSet, basename='location')
router.register(r'notifications', views.NotificationViewSet, basename='notification')
router.register(r'dashboard', dashboard_views.UserDashboardAPIViewSet, basename='dashboard')

urlpatterns = [
    # Frontend views
    path('', views.HomeView.as_view(), name='home'),
    path('dashboard/', dashboard_views.UserDashboardView.as_view(), name='dashboard'),
    
    # API endpoints
    path('categories/', include(router.urls)),
    path('locations/', include(router.urls)),
    path('notifications/', include(router.urls)),
    path('dashboard/', include(router.urls)),
    path('status/', views.api_status, name='api_status'),
]
