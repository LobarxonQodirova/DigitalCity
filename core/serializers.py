"""
Core app serializers with comprehensive field definitions and documentation.
"""

from rest_framework import serializers
from drf_spectacular.utils import extend_schema_serializer
from .models import ServiceCategory, Location, Notification


@extend_schema_serializer(
    examples=[
        {
            "id": 1,
            "name": "Ovqatlanish joylari",
            "description": "Restoranlar va kafelar",
            "icon": "fa-utensils",
            "color": "#FF6B6B",
            "is_active": True
        }
    ]
)
class ServiceCategorySerializer(serializers.ModelSerializer):
    """Service category serializer with all fields"""
    
    class Meta:
        model = ServiceCategory
        fields = ['id', 'name', 'description', 'icon', 'color', 'is_active']
        read_only_fields = ['id']


@extend_schema_serializer(
    examples=[
        {
            "id": 1,
            "name": "Toshkent markazi",
            "latitude": "41.2995",
            "longitude": "69.2401",
            "address": "Amir Temur ko'chasi, 1",
            "district": "Yunusobod",
            "region": "Toshkent shahri"
        }
    ]
)
class LocationSerializer(serializers.ModelSerializer):
    """Location serializer with coordinate and address information"""
    
    class Meta:
        model = Location
        fields = ['id', 'name', 'latitude', 'longitude', 'address', 'district', 'region']
        read_only_fields = ['id']


@extend_schema_serializer(
    examples=[
        {
            "id": 1,
            "user": 1,
            "notification_type": "booking",
            "title": "Navbat tasdiqlandi",
            "message": "Sizning navbatingiz tasdiqlandi",
            "is_read": False,
            "action_url": "/api/v1/bookings/1/",
            "created_at": "2024-01-15T10:30:00Z"
        }
    ]
)
class NotificationSerializer(serializers.ModelSerializer):
    """Notification serializer for in-app notifications"""
    
    class Meta:
        model = Notification
        fields = ['id', 'user', 'notification_type', 'title', 'message', 'is_read', 'action_url', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class NotificationListSerializer(serializers.ModelSerializer):
    """Notification list serializer with unread count"""
    
    unread_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Notification
        fields = ['id', 'notification_type', 'title', 'message', 'is_read', 'action_url', 'created_at', 'unread_count']
        read_only_fields = ['id', 'created_at']
    
    def get_unread_count(self, obj):
        """Get unread notification count for the user"""
        if hasattr(obj, 'user'):
            return Notification.objects.filter(user=obj.user, is_read=False).count()
        return 0
