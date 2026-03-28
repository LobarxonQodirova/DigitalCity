"""
Enhanced review system utilities with moderation, replies, and photo support.
"""

from django.db.models import Avg, Count, Q
from django.core.exceptions import ValidationError
from typing import Dict, List, Optional, Tuple
from django.contrib.auth.models import User


class ReviewUtils:
    """Utility class for review operations"""
    
    @staticmethod
    def calculate_service_rating(service_instance, review_model) -> Dict[str, float]:
        """
        Calculate average rating and rating distribution for a service.
        
        Args:
            service_instance: The service instance (e.g., BeautySalon, MedicalClinic)
            review_model: The review model class
        
        Returns:
            Dict with rating statistics
        """
        reviews = review_model.objects.filter(
            **{review_model._meta.get_field('service_field').name: service_instance}
        ).filter(is_moderated=True)
        
        if not reviews.exists():
            return {
                'average_rating': 0.0,
                'total_reviews': 0,
                'rating_distribution': {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
            }
        
        # Calculate average
        avg_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0.0
        
        # Get rating distribution
        distribution = reviews.values('rating').annotate(count=Count('id'))
        rating_dist = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for item in distribution:
            rating_dist[item['rating']] = item['count']
        
        return {
            'average_rating': round(avg_rating, 2),
            'total_reviews': reviews.count(),
            'rating_distribution': rating_dist
        }
    
    @staticmethod
    def update_service_rating(service_instance, review_model):
        """
        Update service rating and review count.
        
        Args:
            service_instance: The service instance
            review_model: The review model class
        """
        stats = ReviewUtils.calculate_service_rating(service_instance, review_model)
        
        # Update service rating and review count
        if hasattr(service_instance, 'rating'):
            service_instance.rating = stats['average_rating']
        if hasattr(service_instance, 'review_count'):
            service_instance.review_count = stats['total_reviews']
        service_instance.save(update_fields=['rating', 'review_count'])
    
    @staticmethod
    def can_user_review(user: User, service_instance, review_model) -> Tuple[bool, Optional[str]]:
        """
        Check if user can leave a review.
        
        Args:
            user: The user attempting to review
            service_instance: The service being reviewed
            review_model: The review model class
        
        Returns:
            Tuple of (can_review, error_message)
        """
        if not user.is_authenticated:
            return False, "Sharh qoldirish uchun tizimga kirish kerak"
        
        # Check if user already reviewed
        service_field = None
        for field in review_model._meta.get_fields():
            if hasattr(field, 'related_model') and field.related_model == service_instance.__class__:
                service_field = field.name
                break
        
        if service_field:
            existing_review = review_model.objects.filter(
                user=user,
                **{service_field: service_instance}
            ).exists()
            
            if existing_review:
                return False, "Siz allaqachon bu xizmat uchun sharh qoldirgansiz"
        
        return True, None
    
    @staticmethod
    def moderate_review(review_instance, action: str, moderator: User) -> Tuple[bool, Optional[str]]:
        """
        Moderate a review (approve/reject).
        
        Args:
            review_instance: The review instance
            action: 'approve' or 'reject'
            moderator: The user performing moderation
        
        Returns:
            Tuple of (success, error_message)
        """
        if not moderator.is_staff:
            return False, "Faqat moderatorlar sharhlarni moderatsiya qilishi mumkin"
        
        if action == 'approve':
            review_instance.is_moderated = True
            review_instance.save(update_fields=['is_moderated'])
            
            # Update service rating
            # This would need to be implemented per service type
            return True, None
        
        elif action == 'reject':
            review_instance.is_moderated = False
            review_instance.save(update_fields=['is_moderated'])
            return True, None
        
        return False, "Noto'g'ri amal"
    
    @staticmethod
    def get_review_statistics(service_instance, review_model) -> Dict:
        """
        Get comprehensive review statistics.
        
        Args:
            service_instance: The service instance
            review_model: The review model class
        
        Returns:
            Dict with review statistics
        """
        service_field = None
        for field in review_model._meta.get_fields():
            if hasattr(field, 'related_model') and field.related_model == service_instance.__class__:
                service_field = field.name
                break
        
        if not service_field:
            return {}
        
        reviews = review_model.objects.filter(**{service_field: service_instance})
        
        stats = {
            'total_reviews': reviews.count(),
            'moderated_reviews': reviews.filter(is_moderated=True).count(),
            'pending_reviews': reviews.filter(is_moderated=False).count(),
            'verified_reviews': reviews.filter(is_verified=True).count(),
            'average_rating': reviews.filter(is_moderated=True).aggregate(Avg('rating'))['rating__avg'] or 0.0,
            'rating_breakdown': {}
        }
        
        # Rating breakdown
        for rating in range(1, 6):
            count = reviews.filter(rating=rating, is_moderated=True).count()
            stats['rating_breakdown'][rating] = {
                'count': count,
                'percentage': round((count / stats['moderated_reviews'] * 100) if stats['moderated_reviews'] > 0 else 0, 2)
            }
        
        return stats


class ReviewModeration:
    """Review moderation helper"""
    
    @staticmethod
    def check_review_content(review_text: str) -> Tuple[bool, Optional[str]]:
        """
        Check review content for inappropriate language.
        
        Args:
            review_text: The review text to check
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Basic validation
        if len(review_text.strip()) < 10:
            return False, "Sharh kamida 10 ta belgidan iborat bo'lishi kerak"
        
        if len(review_text) > 2000:
            return False, "Sharh 2000 ta belgidan oshmasligi kerak"
        
        # Check for spam patterns (simple example)
        spam_keywords = ['spam', 'advertisement']  # Add more as needed
        review_lower = review_text.lower()
        for keyword in spam_keywords:
            if keyword in review_lower:
                return False, "Sharhda spam kontent aniqlandi"
        
        return True, None
    
    @staticmethod
    def auto_moderate_review(review_instance) -> bool:
        """
        Automatically moderate review based on content.
        
        Args:
            review_instance: The review instance
        
        Returns:
            True if approved, False if needs manual review
        """
        is_valid, error = ReviewModeration.check_review_content(review_instance.comment)
        
        if is_valid and review_instance.rating >= 3:
            # Auto-approve positive reviews with valid content
            review_instance.is_moderated = True
            review_instance.save(update_fields=['is_moderated'])
            return True
        
        # Negative reviews or invalid content need manual review
        return False

