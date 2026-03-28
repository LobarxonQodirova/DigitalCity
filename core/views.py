"""
Core app views with enhanced functionality, caching, and geolocation support.
"""

import math
from django.shortcuts import render
from django.http import JsonResponse
from django.views.generic import TemplateView
from django.core.cache import cache
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema, OpenApiParameter
from .models import ServiceCategory, Location, Notification
from .serializers import (
    ServiceCategorySerializer,
    LocationSerializer,
    NotificationSerializer,
    NotificationListSerializer
)


class HomeView(TemplateView):
    """Asosiy sahifa - Modern landing page"""
    template_name = 'core/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Cache categories for 1 hour
        cache_key = 'active_categories'
        categories = cache.get(cache_key)
        if categories is None:
            categories = ServiceCategory.objects.filter(is_active=True).select_related()
            cache.set(cache_key, categories, 3600)
        context['categories'] = categories
        return context


class ServiceCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Xizmat kategoriyalari API ViewSet.
    
    Provides read-only access to service categories with caching.
    """
    queryset = ServiceCategory.objects.filter(is_active=True)
    serializer_class = ServiceCategorySerializer
    
    @extend_schema(
        summary="List all service categories",
        description="Retrieve a list of all active service categories",
        tags=['Core']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @extend_schema(
        summary="Retrieve a service category",
        description="Get detailed information about a specific service category",
        tags=['Core']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class LocationViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Joylashuvlar API ViewSet.
    
    Provides location data with geolocation-based search capabilities.
    """
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    
    @extend_schema(
        summary="List all locations",
        description="Retrieve a list of all locations",
        tags=['Core']
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)
    
    @extend_schema(
        summary="Retrieve a location",
        description="Get detailed information about a specific location",
        tags=['Core']
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
    
    @extend_schema(
        summary="Find nearby locations",
        description="Find locations within a specified radius from given coordinates",
        parameters=[
            OpenApiParameter(
                name='lat',
                type=float,
                location=OpenApiParameter.QUERY,
                description='Latitude',
                required=True
            ),
            OpenApiParameter(
                name='lng',
                type=float,
                location=OpenApiParameter.QUERY,
                description='Longitude',
                required=True
            ),
            OpenApiParameter(
                name='radius',
                type=float,
                location=OpenApiParameter.QUERY,
                description='Search radius in kilometers (default: 10)',
                required=False
            ),
        ],
        tags=['Core']
    )
    @action(detail=False, methods=['get'])
    def nearby(self, request):
        """
        Yaqin joylashuvlarni topish.
        
        Uses Haversine formula to calculate distances between coordinates.
        """
        lat = request.query_params.get('lat')
        lng = request.query_params.get('lng')
        radius = float(request.query_params.get('radius', 10))  # km
        
        if not lat or not lng:
            return Response(
                {'error': 'Latitude va longitude kerak'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            lat = float(lat)
            lng = float(lng)
        except (ValueError, TypeError):
            return Response(
                {'error': 'Noto\'g\'ri koordinatalar'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Haversine formula to calculate distance
        def haversine_distance(lat1, lon1, lat2, lon2):
            """
            Calculate the great circle distance between two points
            on the earth (specified in decimal degrees)
            Returns distance in kilometers
            """
            # Convert decimal degrees to radians
            lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
            
            # Haversine formula
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
            c = 2 * math.asin(math.sqrt(a))
            
            # Radius of earth in kilometers
            r = 6371
            
            return c * r
        
        # Get all locations and calculate distances
        locations = self.get_queryset()
        nearby_locations = []
        
        for location in locations:
            distance = haversine_distance(
                lat, lng,
                float(location.latitude),
                float(location.longitude)
            )
            
            if distance <= radius:
                serializer = self.get_serializer(location)
                location_data = serializer.data
                location_data['distance'] = round(distance, 2)
                nearby_locations.append(location_data)
        
        # Sort by distance
        nearby_locations.sort(key=lambda x: x['distance'])
        
        return Response({
            'count': len(nearby_locations),
            'radius': radius,
            'center': {'lat': lat, 'lng': lng},
            'results': nearby_locations
        })
    
    @extend_schema(
        summary="Search locations",
        description="Search locations by name, address, district, or region",
        parameters=[
            OpenApiParameter(
                name='q',
                type=str,
                location=OpenApiParameter.QUERY,
                description='Search query',
                required=True
            ),
        ],
        tags=['Core']
    )
    @action(detail=False, methods=['get'])
    def search(self, request):
        """Qidiruv funksiyasi"""
        query = request.query_params.get('q', '').strip()
        
        if not query:
            return Response(
                {'error': 'Qidiruv so\'zi kerak'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Search in name, address, district, and region
        locations = Location.objects.filter(
            name__icontains=query
        ) | Location.objects.filter(
            address__icontains=query
        ) | Location.objects.filter(
            district__icontains=query
        ) | Location.objects.filter(
            region__icontains=query
        )
        
        serializer = self.get_serializer(locations, many=True)
        return Response({
            'count': locations.count(),
            'query': query,
            'results': serializer.data
        })


class NotificationViewSet(viewsets.ModelViewSet):
    """
    Notification API ViewSet.
    
    Provides access to user notifications.
    """
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """Return notifications for the current user"""
        return Notification.objects.filter(user=self.request.user)
    
    @extend_schema(
        summary="List user notifications",
        description="Retrieve all notifications for the authenticated user",
        tags=['Core']
    )
    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        unread_count = queryset.filter(is_read=False).count()
        
        serializer = NotificationListSerializer(queryset, many=True)
        return Response({
            'count': queryset.count(),
            'unread_count': unread_count,
            'results': serializer.data
        })
    
    @extend_schema(
        summary="Mark notification as read",
        description="Mark a specific notification as read",
        tags=['Core']
    )
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Mark notification as read"""
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({'status': 'marked_as_read'})
    
    @extend_schema(
        summary="Mark all notifications as read",
        description="Mark all user notifications as read",
        tags=['Core']
    )
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Mark all notifications as read"""
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({'status': 'all_marked_as_read', 'updated_count': updated})
    
    @extend_schema(
        summary="Get unread count",
        description="Get count of unread notifications",
        tags=['Core']
    )
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get unread notification count"""
        count = self.get_queryset().filter(is_read=False).count()
        return Response({'unread_count': count})


def api_status(request):
    """
    API holati va versiya ma'lumotlari.
    
    Returns API status, version, and system information.
    """
    from django.conf import settings
    
    return JsonResponse({
        'status': 'active',
        'message': 'Raqamli Tuproqqal\'a API ishlamoqda',
        'version': '2.0.0',
        'api_version': getattr(settings, 'API_VERSION', 'v1'),
        'documentation': {
            'swagger': '/api/docs/',
            'redoc': '/api/redoc/',
            'schema': '/api/schema/',
        },
        'endpoints': {
            'auth': '/api/v1/auth/',
            'categories': '/api/v1/categories/',
            'locations': '/api/v1/locations/',
            'notifications': '/api/v1/notifications/',
        },
        'features': [
            'JWT Authentication',
            'API Versioning',
            'Geolocation Search',
            'Advanced Filtering',
            'Comprehensive Documentation',
            'Notification System',
        ]
    })
