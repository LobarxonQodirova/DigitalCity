"""
URL configuration for raaqamli_tuproqqala project.

Production-ready URL routing with API versioning and comprehensive documentation.
"""

from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

# API v1 URLs
api_v1_patterns = [
    path('', include('core.urls')),
    path('food/', include('food_services.urls')),
    path('beauty/', include('beauty_salons.urls')),
    path('medical/', include('medical_clinics.urls')),
    path('home/', include('home_services.urls')),
    path('transport/', include('transport_services.urls')),
    path('cleaning/', include('cleaning_services.urls')),
    path('social/', include('social_assistance.urls')),
    path('announcements/', include('announcements.urls')),
    path('emergency/', include('emergency_services.urls')),
]

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),
    
    # Authentication (Django Allauth)
    path('accounts/', include('allauth.urls')),
    
    # API Versioning
    path('api/v1/', include(api_v1_patterns)),
    
    # JWT Authentication Endpoints
    path('api/v1/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/v1/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/v1/auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    # API Documentation (drf-spectacular)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    
    # Backward compatibility - redirect old API paths to v1
    path('api/', include(api_v1_patterns)),
    
    # Frontend
    path('', include('core.urls')),
]

# Customize admin site
admin.site.site_header = "Raqamli Tuproqqal'a Admin"
admin.site.site_title = "Tuproqqal'a Admin"
admin.site.index_title = "Boshqaruv paneli"

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
