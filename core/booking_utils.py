"""
Booking system utilities with conflict detection and availability checking.
"""

from datetime import datetime, date, time, timedelta
from typing import List, Dict, Optional, Tuple
from django.db.models import Q
from django.utils import timezone
from django.core.exceptions import ValidationError


class BookingConflictError(Exception):
    """Raised when a booking conflict is detected"""
    pass


class BookingUtils:
    """Utility class for booking operations"""
    
    @staticmethod
    def check_availability(
        service_model,
        provider_field: str,
        date_field: str,
        time_field: str,
        duration_field: Optional[str] = None,
        provider_id: Optional[int] = None,
        appointment_date: date = None,
        appointment_time: time = None,
        duration_minutes: int = 60,
        exclude_appointment_id: Optional[int] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if a time slot is available for booking.
        
        Args:
            service_model: The appointment model class
            provider_field: Field name for the service provider (e.g., 'doctor', 'master')
            date_field: Field name for appointment date
            time_field: Field name for appointment time
            duration_field: Optional field name for service duration
            provider_id: ID of the service provider
            appointment_date: Desired appointment date
            appointment_time: Desired appointment time
            duration_minutes: Duration of the appointment in minutes
            exclude_appointment_id: ID of appointment to exclude from conflict check
        
        Returns:
            Tuple of (is_available, error_message)
        """
        if not appointment_date or not appointment_time:
            return False, "Sana va vaqt ko'rsatilishi kerak"
        
        # Check if date is in the past
        if appointment_date < date.today():
            return False, "O'tgan sana uchun navbat olish mumkin emas"
        
        # Check if date is too far in the future (e.g., 30 days)
        max_days_ahead = 30
        if appointment_date > (date.today() + timedelta(days=max_days_ahead)):
            return False, f"Navbat faqat {max_days_ahead} kun oldin olish mumkin"
        
        # Build query for conflicting appointments
        conflict_query = Q(
            **{date_field: appointment_date},
            **{time_field: appointment_time},
            status__in=['pending', 'confirmed', 'in_progress']
        )
        
        if provider_id:
            conflict_query &= Q(**{provider_field: provider_id})
        
        if exclude_appointment_id:
            conflict_query &= ~Q(id=exclude_appointment_id)
        
        # Check for exact time conflicts
        conflicting = service_model.objects.filter(conflict_query).exists()
        if conflicting:
            return False, "Bu vaqtda boshqa navbat mavjud"
        
        # Check for overlapping time slots
        appointment_start = datetime.combine(appointment_date, appointment_time)
        appointment_end = appointment_start + timedelta(minutes=duration_minutes)
        
        # Get all appointments for the same provider on the same date
        same_date_query = Q(**{date_field: appointment_date})
        if provider_id:
            same_date_query &= Q(**{provider_field: provider_id})
        if exclude_appointment_id:
            same_date_query &= ~Q(id=exclude_appointment_id)
        
        same_date_appointments = service_model.objects.filter(
            same_date_query,
            status__in=['pending', 'confirmed', 'in_progress']
        )
        
        for existing_appointment in same_date_appointments:
            existing_date = getattr(existing_appointment, date_field)
            existing_time = getattr(existing_appointment, time_field)
            existing_start = datetime.combine(existing_date, existing_time)
            
            # Get duration of existing appointment
            if duration_field and hasattr(existing_appointment, duration_field):
                existing_duration = getattr(existing_appointment, duration_field)
                if isinstance(existing_duration, int):
                    existing_end = existing_start + timedelta(minutes=existing_duration)
                else:
                    # Default duration if not specified
                    existing_end = existing_start + timedelta(minutes=60)
            else:
                # Default duration
                existing_end = existing_start + timedelta(minutes=60)
            
            # Check for overlap
            if (appointment_start < existing_end and appointment_end > existing_start):
                return False, f"Bu vaqt {existing_time.strftime('%H:%M')} da boshqa navbat bilan to'qnashadi"
        
        return True, None
    
    @staticmethod
    def get_available_time_slots(
        service_model,
        provider_field: str,
        date_field: str,
        time_field: str,
        provider_id: int,
        appointment_date: date,
        working_hours: Dict[str, str] = None,
        slot_duration_minutes: int = 30,
        break_times: List[Tuple[time, time]] = None
    ) -> List[time]:
        """
        Get available time slots for a given date.
        
        Args:
            service_model: The appointment model class
            provider_field: Field name for the service provider
            date_field: Field name for appointment date
            time_field: Field name for appointment time
            provider_id: ID of the service provider
            appointment_date: Date to get slots for
            working_hours: Dict with 'start' and 'end' times (e.g., {'start': '09:00', 'end': '18:00'})
            slot_duration_minutes: Duration of each time slot
            break_times: List of (start, end) tuples for break times
        
        Returns:
            List of available time slots
        """
        # Default working hours
        if not working_hours:
            working_hours = {'start': '09:00', 'end': '18:00'}
        
        start_time = datetime.strptime(working_hours.get('start', '09:00'), '%H:%M').time()
        end_time = datetime.strptime(working_hours.get('end', '18:00'), '%H:%M').time()
        
        # Get existing appointments for this date and provider
        existing_appointments = service_model.objects.filter(
            **{provider_field: provider_id},
            **{date_field: appointment_date},
            status__in=['pending', 'confirmed', 'in_progress']
        ).order_by(time_field)
        
        # Generate all possible time slots
        available_slots = []
        current_time = start_time
        
        while current_time < end_time:
            # Check if current time is in break time
            is_break = False
            if break_times:
                for break_start, break_end in break_times:
                    if break_start <= current_time < break_end:
                        is_break = True
                        current_time = break_end
                        break
            
            if not is_break:
                # Check if this slot conflicts with existing appointments
                slot_start = datetime.combine(appointment_date, current_time)
                slot_end = slot_start + timedelta(minutes=slot_duration_minutes)
                
                has_conflict = False
                for appointment in existing_appointments:
                    appt_date = getattr(appointment, date_field)
                    appt_time = getattr(appointment, time_field)
                    appt_start = datetime.combine(appt_date, appt_time)
                    appt_end = appt_start + timedelta(minutes=60)  # Default duration
                    
                    if slot_start < appt_end and slot_end > appt_start:
                        has_conflict = True
                        break
                
                if not has_conflict:
                    available_slots.append(current_time)
            
            # Move to next slot
            current_datetime = datetime.combine(date.today(), current_time)
            next_datetime = current_datetime + timedelta(minutes=slot_duration_minutes)
            current_time = next_datetime.time()
        
        return available_slots
    
    @staticmethod
    def validate_booking_time(
        appointment_date: date,
        appointment_time: time,
        working_hours: Dict[str, str] = None,
        advance_booking_hours: int = 2
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate if booking time is within working hours and advance booking rules.
        
        Args:
            appointment_date: Desired appointment date
            appointment_time: Desired appointment time
            working_hours: Dict with 'start' and 'end' times
            advance_booking_hours: Minimum hours in advance for booking
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not working_hours:
            working_hours = {'start': '09:00', 'end': '18:00'}
        
        start_time = datetime.strptime(working_hours.get('start', '09:00'), '%H:%M').time()
        end_time = datetime.strptime(working_hours.get('end', '18:00'), '%H:%M').time()
        
        # Check if time is within working hours
        if appointment_time < start_time or appointment_time >= end_time:
            return False, f"Navbat faqat {start_time.strftime('%H:%M')} dan {end_time.strftime('%H:%M')} gacha bo'lishi mumkin"
        
        # Check advance booking requirement
        appointment_datetime = datetime.combine(appointment_date, appointment_time)
        now = timezone.now()
        time_difference = appointment_datetime - now
        
        if time_difference.total_seconds() < (advance_booking_hours * 3600):
            return False, f"Navbat kamida {advance_booking_hours} soat oldin olish kerak"
        
        return True, None
    
    @staticmethod
    def cancel_booking(
        appointment,
        cancellation_hours: int = 24
    ) -> Tuple[bool, Optional[str]]:
        """
        Cancel a booking if within cancellation window.
        
        Args:
            appointment: The appointment instance
            cancellation_hours: Hours before appointment when cancellation is allowed
        
        Returns:
            Tuple of (can_cancel, error_message)
        """
        if appointment.status == 'cancelled':
            return False, "Navbat allaqachon bekor qilingan"
        
        if appointment.status == 'completed':
            return False, "Yakunlangan navbatni bekor qilish mumkin emas"
        
        # Get appointment datetime
        appointment_date = getattr(appointment, 'appointment_date', None)
        appointment_time = getattr(appointment, 'appointment_time', None)
        
        if not appointment_date or not appointment_time:
            return False, "Navbat sanasi va vaqti topilmadi"
        
        appointment_datetime = datetime.combine(appointment_date, appointment_time)
        now = timezone.now()
        time_until_appointment = appointment_datetime - now
        
        if time_until_appointment.total_seconds() < (cancellation_hours * 3600):
            return False, f"Navbat {cancellation_hours} soatdan kam vaqt qolgan bo'lsa bekor qilish mumkin emas"
        
        return True, None

