"""
Core app models with database indexes for optimal performance.
"""

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator


class Location(models.Model):
    """Joylashuv modeli - Location model with geolocation support"""
    name = models.CharField(max_length=200, verbose_name="Joylashuv nomi", db_index=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, verbose_name="Kenglik")
    longitude = models.DecimalField(max_digits=9, decimal_places=6, verbose_name="Uzunlik")
    address = models.TextField(verbose_name="To'liq manzil")
    district = models.CharField(max_length=100, verbose_name="Tuman/Shahar", db_index=True)
    region = models.CharField(max_length=100, verbose_name="Viloyat", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqt")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqt")
    
    class Meta:
        verbose_name = "Joylashuv"
        verbose_name_plural = "Joylashuvlar"
        indexes = [
            models.Index(fields=['latitude', 'longitude'], name='location_coords_idx'),
            models.Index(fields=['district', 'region'], name='location_area_idx'),
            models.Index(fields=['name'], name='location_name_idx'),
        ]
        ordering = ['name']
    
    def __str__(self):
        return self.name


class ServiceCategory(models.Model):
    """Xizmat kategoriyasi - Service category model"""
    name = models.CharField(max_length=100, verbose_name="Kategoriya nomi", db_index=True, unique=True)
    description = models.TextField(blank=True, verbose_name="Tavsif")
    icon = models.CharField(max_length=50, blank=True, verbose_name="Icon")
    color = models.CharField(max_length=7, default="#007bff", verbose_name="Rang")
    is_active = models.BooleanField(default=True, verbose_name="Faol", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqt")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqt")
    
    class Meta:
        verbose_name = "Xizmat kategoriyasi"
        verbose_name_plural = "Xizmat kategoriyalari"
        indexes = [
            models.Index(fields=['is_active'], name='category_active_idx'),
            models.Index(fields=['name'], name='category_name_idx'),
        ]
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Notification(models.Model):
    """In-app notification model"""
    NOTIFICATION_TYPES = [
        ('booking', 'Navbat'),
        ('review', 'Sharh'),
        ('message', 'Xabar'),
        ('system', 'Tizim'),
        ('promotion', 'Aksiya'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', db_index=True)
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, verbose_name="Xabar turi")
    title = models.CharField(max_length=200, verbose_name="Sarlavha")
    message = models.TextField(verbose_name="Xabar")
    is_read = models.BooleanField(default=False, verbose_name="O'qilgan", db_index=True)
    action_url = models.URLField(blank=True, verbose_name="Havola")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqt", db_index=True)
    
    class Meta:
        verbose_name = "Xabar"
        verbose_name_plural = "Xabarlar"
        indexes = [
            models.Index(fields=['user', 'is_read'], name='notification_user_read_idx'),
            models.Index(fields=['user', 'created_at'], name='notification_user_created_idx'),
            models.Index(fields=['notification_type', 'created_at'], name='notification_type_created_idx'),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.title}"


class BaseService(models.Model):
    """Asosiy xizmat modeli - Base service model for inheritance"""
    name = models.CharField(max_length=200, verbose_name="Xizmat nomi", db_index=True)
    description = models.TextField(verbose_name="Tavsif")
    location = models.ForeignKey(Location, on_delete=models.CASCADE, verbose_name="Joylashuv", db_index=True)
    phone = models.CharField(max_length=20, verbose_name="Telefon", db_index=True)
    email = models.EmailField(blank=True, verbose_name="Email", db_index=True)
    website = models.URLField(blank=True, verbose_name="Veb-sayt")
    rating = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
        verbose_name="Reyting",
        db_index=True
    )
    review_count = models.PositiveIntegerField(default=0, verbose_name="Sharhlar soni")
    is_active = models.BooleanField(default=True, verbose_name="Faol", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqt", db_index=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqt")
    
    class Meta:
        abstract = True
        indexes = [
            models.Index(fields=['is_active', 'rating'], name='service_active_rating_idx'),
            models.Index(fields=['location', 'is_active'], name='service_location_active_idx'),
            models.Index(fields=['created_at'], name='service_created_idx'),
        ]
    
    def __str__(self):
        return self.name


class Review(models.Model):
    """Sharh modeli - Review model for service reviews"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Foydalanuvchi", db_index=True)
    rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Reyting",
        db_index=True
    )
    comment = models.TextField(verbose_name="Sharh")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqt", db_index=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilangan vaqt")
    is_verified = models.BooleanField(default=False, verbose_name="Tasdiqlangan")
    is_moderated = models.BooleanField(default=False, verbose_name="Moderatsiya qilingan")
    helpful_count = models.PositiveIntegerField(default=0, verbose_name="Foydali deb topilgan")
    reply = models.TextField(blank=True, verbose_name="Javob")
    reply_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)s_replies',
        verbose_name="Javob bergan"
    )
    reply_at = models.DateTimeField(null=True, blank=True, verbose_name="Javob vaqti")
    
    class Meta:
        abstract = True
        verbose_name = "Sharh"
        verbose_name_plural = "Sharhlar"
        indexes = [
            models.Index(fields=['user', 'created_at'], name='review_user_created_idx'),
            models.Index(fields=['rating', 'is_moderated'], name='review_rating_moderated_idx'),
            models.Index(fields=['is_verified', 'is_moderated'], name='review_verified_moderated_idx'),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.rating} yulduz"


# Temporarily commented out - Review is abstract, these models need to be refactored
# to use GenericForeignKey or be moved to specific review models
# class ReviewPhoto(models.Model):
#     """Review photo model for attaching images to reviews"""
#     review = models.ForeignKey(
#         'Review',
#         on_delete=models.CASCADE,
#         related_name='photos',
#         verbose_name="Sharh"
#     )
#     photo = models.ImageField(upload_to='reviews/photos/', verbose_name="Rasm")
#     uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="Yuklangan vaqt")
#     is_approved = models.BooleanField(default=False, verbose_name="Tasdiqlangan")
#     
#     class Meta:
#         verbose_name = "Sharh rasmi"
#         verbose_name_plural = "Sharh rasmlari"
#         ordering = ['-uploaded_at']
#     
#     def __str__(self):
#         return f"Photo for review {self.review.id}"


# class ReviewHelpful(models.Model):
#     """Track helpful/unhelpful votes on reviews"""
#     review = models.ForeignKey(
#         'Review',
#         on_delete=models.CASCADE,
#         related_name='helpful_votes',
#         verbose_name="Sharh"
#     )
#     user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Foydalanuvchi")
#     is_helpful = models.BooleanField(default=True, verbose_name="Foydali")
#     created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqt")
#     
#     class Meta:
#         verbose_name = "Foydali ovoz"
#         verbose_name_plural = "Foydali ovozlar"
#         unique_together = ['review', 'user']
#         indexes = [
#             models.Index(fields=['review', 'is_helpful'], name='review_helpful_idx'),
#         ]
#     
#     def __str__(self):
#         return f"{self.user.username} - {'Foydali' if self.is_helpful else 'Foydali emas'}"
