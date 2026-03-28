"""
User dashboard views with statistics and personal information.
"""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views.generic import TemplateView
from django.db.models import Count, Q, Avg
from django.utils import timezone
from datetime import timedelta
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from .models import Notification


@method_decorator(login_required, name='dispatch')
class UserDashboardView(TemplateView):
    """User dashboard view"""
    template_name = 'core/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        
        # Get user statistics
        stats = {
            'total_notifications': Notification.objects.filter(user=user).count(),
            'unread_notifications': Notification.objects.filter(user=user, is_read=False).count(),
            'recent_notifications': Notification.objects.filter(user=user).order_by('-created_at')[:5],
        }
        
        # Try to get bookings from various services
        # This is a generic approach - in production, you'd aggregate from all service apps
        bookings_stats = {
            'total_bookings': 0,
            'upcoming_bookings': 0,
            'completed_bookings': 0,
            'cancelled_bookings': 0,
        }
        
        # Get notifications by type
        notifications_by_type = Notification.objects.filter(user=user).values(
            'notification_type'
        ).annotate(
            count=Count('id')
        )
        
        context.update({
            'user': user,
            'stats': stats,
            'bookings_stats': bookings_stats,
            'notifications_by_type': notifications_by_type,
        })
        
        return context


class UserDashboardAPIViewSet(viewsets.ViewSet):
    """
    User dashboard API endpoints.
    
    Provides statistics and personal data for authenticated users.
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @extend_schema(
        summary="Get user dashboard statistics",
        description="Retrieve comprehensive statistics for the authenticated user",
        tags=['User Dashboard']
    )
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get user statistics"""
        user = request.user
        
        # Notification statistics
        notifications = Notification.objects.filter(user=user)
        notification_stats = {
            'total': notifications.count(),
            'unread': notifications.filter(is_read=False).count(),
            'by_type': list(notifications.values('notification_type').annotate(
                count=Count('id')
            )),
        }
        
        # Time-based statistics
        now = timezone.now()
        last_7d = now - timedelta(days=7)
        last_30d = now - timedelta(days=30)
        
        time_stats = {
            'notifications_7d': notifications.filter(created_at__gte=last_7d).count(),
            'notifications_30d': notifications.filter(created_at__gte=last_30d).count(),
        }
        
        # User account info
        account_info = {
            'username': user.username,
            'email': user.email,
            'date_joined': user.date_joined,
            'last_login': user.last_login,
            'is_staff': user.is_staff,
        }
        
        return Response({
            'notification_stats': notification_stats,
            'time_stats': time_stats,
            'account_info': account_info,
        })
    
    @extend_schema(
        summary="Get user activity",
        description="Retrieve recent user activity",
        tags=['User Dashboard']
    )
    @action(detail=False, methods=['get'])
    def activity(self, request):
        """Get user activity"""
        user = request.user
        
        # Recent notifications
        recent_notifications = Notification.objects.filter(
            user=user
        ).order_by('-created_at')[:10]
        
        from .serializers import NotificationSerializer
        notification_serializer = NotificationSerializer(recent_notifications, many=True)
        
        return Response({
            'recent_notifications': notification_serializer.data,
        })
    
    @extend_schema(
        summary="Get user preferences",
        description="Retrieve user preferences and settings",
        tags=['User Dashboard']
    )
    @action(detail=False, methods=['get', 'post'])
    def preferences(self, request):
        """Get or update user preferences"""
        if request.method == 'GET':
            # Return current preferences (can be extended with UserProfile model)
            return Response({
                'email_notifications': True,
                'sms_notifications': False,
                'language': 'uz',
                'theme': 'light',
            })
        else:
            # Update preferences (placeholder - implement with UserProfile model)
            return Response({
                'status': 'preferences_updated',
                'message': 'Preferences updated successfully'
            })

