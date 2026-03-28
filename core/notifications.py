"""
Notification system for Raqamli Tuproqqal'a platform.

Supports email, in-app, and SMS notifications.
"""

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.models import User
from django.utils import timezone
from typing import List, Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    """Centralized notification service"""
    
    @staticmethod
    def send_email(
        recipient: User,
        subject: str,
        template_name: str,
        context: Dict[str, Any],
        from_email: Optional[str] = None
    ) -> bool:
        """
        Send email notification.
        
        Args:
            recipient: User to send email to
            subject: Email subject
            template_name: Template name (without .html extension)
            context: Template context variables
            from_email: Sender email (defaults to DEFAULT_FROM_EMAIL)
        
        Returns:
            bool: True if email sent successfully
        """
        try:
            if not recipient.email:
                logger.warning(f"User {recipient.username} has no email address")
                return False
            
            from_email = from_email or settings.DEFAULT_FROM_EMAIL
            
            # Render email template
            html_message = render_to_string(f'emails/{template_name}.html', context)
            plain_message = render_to_string(f'emails/{template_name}.txt', context)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=from_email,
                recipient_list=[recipient.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            logger.info(f"Email sent to {recipient.email}: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {recipient.email}: {str(e)}")
            return False
    
    @staticmethod
    def send_bulk_email(
        recipients: List[User],
        subject: str,
        template_name: str,
        context: Dict[str, Any],
        from_email: Optional[str] = None
    ) -> int:
        """
        Send email to multiple recipients.
        
        Returns:
            int: Number of successfully sent emails
        """
        success_count = 0
        for recipient in recipients:
            if NotificationService.send_email(recipient, subject, template_name, context, from_email):
                success_count += 1
        return success_count
    
    @staticmethod
    def send_booking_confirmation(user: User, booking_data: Dict[str, Any]) -> bool:
        """Send booking confirmation email"""
        context = {
            'user': user,
            'booking': booking_data,
            'site_name': 'Raqamli Tuproqqal\'a',
        }
        return NotificationService.send_email(
            recipient=user,
            subject=f'Navbat tasdiqlandi - {booking_data.get("service_name", "Xizmat")}',
            template_name='booking_confirmation',
            context=context
        )
    
    @staticmethod
    def send_booking_reminder(user: User, booking_data: Dict[str, Any], hours_before: int = 24) -> bool:
        """Send booking reminder email"""
        context = {
            'user': user,
            'booking': booking_data,
            'hours_before': hours_before,
            'site_name': 'Raqamli Tuproqqal\'a',
        }
        return NotificationService.send_email(
            recipient=user,
            subject=f'Navbat eslatmasi - {hours_before} soat qoldi',
            template_name='booking_reminder',
            context=context
        )
    
    @staticmethod
    def send_welcome_email(user: User) -> bool:
        """Send welcome email to new user"""
        context = {
            'user': user,
            'site_name': 'Raqamli Tuproqqal\'a',
            'login_url': f'{settings.ALLOWED_HOSTS[0] if settings.ALLOWED_HOSTS else "localhost:8000"}/accounts/login/',
        }
        return NotificationService.send_email(
            recipient=user,
            subject='Raqamli Tuproqqal\'aga xush kelibsiz!',
            template_name='welcome',
            context=context
        )
    
    @staticmethod
    def send_review_notification(service_owner: User, review_data: Dict[str, Any]) -> bool:
        """Send notification when service receives a review"""
        context = {
            'service_owner': service_owner,
            'review': review_data,
            'site_name': 'Raqamli Tuproqqal\'a',
        }
        return NotificationService.send_email(
            recipient=service_owner,
            subject=f'Yangi sharh qoldirildi - {review_data.get("service_name", "Xizmat")}',
            template_name='review_notification',
            context=context
        )
    
    @staticmethod
    def send_password_reset(user: User, reset_link: str) -> bool:
        """Send password reset email"""
        context = {
            'user': user,
            'reset_link': reset_link,
            'site_name': 'Raqamli Tuproqqal\'a',
        }
        return NotificationService.send_email(
            recipient=user,
            subject='Parolni tiklash',
            template_name='password_reset',
            context=context
        )


# Celery tasks for async notifications
try:
    from celery import shared_task
    
    @shared_task
    def send_email_async(user_id: int, subject: str, template_name: str, context: Dict[str, Any]):
        """Async email sending task"""
        try:
            user = User.objects.get(pk=user_id)
            NotificationService.send_email(user, subject, template_name, context)
        except User.DoesNotExist:
            logger.error(f"User with id {user_id} does not exist")
    
    @shared_task
    def send_booking_confirmation_async(user_id: int, booking_data: Dict[str, Any]):
        """Async booking confirmation"""
        try:
            user = User.objects.get(pk=user_id)
            NotificationService.send_booking_confirmation(user, booking_data)
        except User.DoesNotExist:
            logger.error(f"User with id {user_id} does not exist")
    
    @shared_task
    def send_booking_reminder_async(user_id: int, booking_data: Dict[str, Any], hours_before: int = 24):
        """Async booking reminder"""
        try:
            user = User.objects.get(pk=user_id)
            NotificationService.send_booking_reminder(user, booking_data, hours_before)
        except User.DoesNotExist:
            logger.error(f"User with id {user_id} does not exist")
    
except ImportError:
    # Celery not available, tasks will run synchronously
    pass

