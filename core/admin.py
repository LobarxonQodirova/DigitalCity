"""
Enhanced Django admin configuration with analytics, bulk actions, and custom views.
"""

from django.contrib import admin
from django.contrib.admin import AdminSite
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import render
from django.db.models import Count, Avg, Q
from django.utils import timezone
from datetime import timedelta
from .models import ServiceCategory, Location, Notification


# Customize admin site
admin.site.site_header = "Raqamli Tuproqqal'a Admin Panel"
admin.site.site_title = "Tuproqqal'a Admin"
admin.site.index_title = "Boshqaruv paneli"


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    """Enhanced Service Category Admin"""
    list_display = ['name', 'is_active', 'color_display', 'icon_display', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']
    list_editable = ['is_active']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Asosiy ma\'lumotlar', {
            'fields': ('name', 'description', 'is_active')
        }),
        ('Ko\'rinish', {
            'fields': ('icon', 'color')
        }),
        ('Vaqt', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def color_display(self, obj):
        """Display color as a colored box"""
        return format_html(
            '<div style="width: 30px; height: 30px; background-color: {}; border: 1px solid #ccc; border-radius: 4px;"></div>',
            obj.color
        )
    color_display.short_description = 'Rang'
    
    def icon_display(self, obj):
        """Display icon"""
        if obj.icon:
            return format_html('<i class="fas {}"></i>', obj.icon)
        return '-'
    icon_display.short_description = 'Icon'
    
    actions = ['activate_categories', 'deactivate_categories']
    
    def activate_categories(self, request, queryset):
        """Bulk activate categories"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} ta kategoriya faollashtirildi.')
    activate_categories.short_description = "Tanlangan kategoriyalarni faollashtirish"
    
    def deactivate_categories(self, request, queryset):
        """Bulk deactivate categories"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} ta kategoriya o\'chirildi.')
    deactivate_categories.short_description = "Tanlangan kategoriyalarni o'chirish"


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    """Enhanced Location Admin"""
    list_display = ['name', 'district', 'region', 'address_short', 'coordinates', 'created_at']
    list_filter = ['region', 'district', 'created_at']
    search_fields = ['name', 'address', 'district', 'region']
    readonly_fields = ['created_at', 'updated_at', 'map_link']
    
    fieldsets = (
        ('Asosiy ma\'lumotlar', {
            'fields': ('name', 'address')
        }),
        ('Joylashuv', {
            'fields': ('district', 'region', 'latitude', 'longitude', 'map_link')
        }),
        ('Vaqt', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def address_short(self, obj):
        """Short address display"""
        return obj.address[:50] + '...' if len(obj.address) > 50 else obj.address
    address_short.short_description = 'Manzil'
    
    def coordinates(self, obj):
        """Display coordinates with map link"""
        return format_html(
            '<a href="https://www.google.com/maps?q={},{}" target="_blank">'
            '<i class="fas fa-map-marker-alt"></i> {}, {}</a>',
            obj.latitude, obj.longitude, obj.latitude, obj.longitude
        )
    coordinates.short_description = 'Koordinatalar'
    
    def map_link(self, obj):
        """Google Maps link"""
        if obj.latitude and obj.longitude:
            url = f"https://www.google.com/maps?q={obj.latitude},{obj.longitude}"
            return format_html('<a href="{}" target="_blank">Xaritada ko\'rsatish</a>', url)
        return '-'
    map_link.short_description = 'Xarita'


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Notification Admin"""
    list_display = ['user', 'title', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['user__username', 'user__email', 'title', 'message']
    readonly_fields = ['created_at']
    list_editable = ['is_read']
    
    fieldsets = (
        ('Xabar', {
            'fields': ('user', 'notification_type', 'title', 'message', 'action_url', 'is_read')
        }),
        ('Vaqt', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        """Mark notifications as read"""
        updated = queryset.update(is_read=True)
        self.message_user(request, f'{updated} ta xabar o\'qilgan deb belgilandi.')
    mark_as_read.short_description = "Tanlangan xabarlarni o'qilgan deb belgilash"
    
    def mark_as_unread(self, request, queryset):
        """Mark notifications as unread"""
        updated = queryset.update(is_read=False)
        self.message_user(request, f'{updated} ta xabar o\'qilmagan deb belgilandi.')
    mark_as_unread.short_description = "Tanlangan xabarlarni o'qilmagan deb belgilash"


# Custom Admin Dashboard
class CustomAdminSite(AdminSite):
    """Custom admin site with analytics"""
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('analytics/', self.admin_view(self.analytics_view), name='analytics'),
        ]
        return custom_urls + urls
    
    def analytics_view(self, request):
        """Analytics dashboard view"""
        from django.contrib.auth.models import User
        from django.db.models import Count
        
        # Statistics
        stats = {
            'total_users': User.objects.count(),
            'active_categories': ServiceCategory.objects.filter(is_active=True).count(),
            'total_locations': Location.objects.count(),
            'unread_notifications': Notification.objects.filter(is_read=False).count(),
        }
        
        # Recent activity
        recent_notifications = Notification.objects.select_related('user').order_by('-created_at')[:10]
        
        # Category distribution
        category_stats = ServiceCategory.objects.values('name').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Notification type distribution
        notification_stats = Notification.objects.values('notification_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Time-based statistics
        now = timezone.now()
        last_24h = now - timedelta(days=1)
        last_7d = now - timedelta(days=7)
        last_30d = now - timedelta(days=30)
        
        time_stats = {
            'notifications_24h': Notification.objects.filter(created_at__gte=last_24h).count(),
            'notifications_7d': Notification.objects.filter(created_at__gte=last_7d).count(),
            'notifications_30d': Notification.objects.filter(created_at__gte=last_30d).count(),
            'new_users_24h': User.objects.filter(date_joined__gte=last_24h).count(),
            'new_users_7d': User.objects.filter(date_joined__gte=last_7d).count(),
            'new_users_30d': User.objects.filter(date_joined__gte=last_30d).count(),
        }
        
        context = {
            **self.each_context(request),
            'stats': stats,
            'recent_notifications': recent_notifications,
            'category_stats': category_stats,
            'notification_stats': notification_stats,
            'time_stats': time_stats,
            'title': 'Analytics Dashboard',
        }
        
        return render(request, 'admin/analytics.html', context)


# Note: CustomAdminSite can be used if needed, but for now we'll use the default
# To use custom admin site, uncomment below and update settings.py
# admin.site = CustomAdminSite(name='admin')
