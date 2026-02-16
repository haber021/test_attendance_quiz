from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.conf import settings as django_settings
from django.db.models import Q, Count, Sum, F, Avg, Min, Max
from django.contrib.sessions.models import Session
from django.db import transaction, IntegrityError
from django.core.paginator import Paginator
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import cache_page, never_cache
from django.core.cache import cache
from django.contrib.sessions.exceptions import SessionInterrupted
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.mail import EmailMessage
from django.conf import settings as django_settings
from django.template.loader import render_to_string
import csv
import json
from io import BytesIO
try:
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False
import traceback
import logging
import os
import base64
from datetime import datetime, timedelta
from decimal import Decimal
import pytz
import threading
try:
    import requests
except Exception:
    requests = None

from .models import (
    Student, Subject, Attendance, SystemSettings,
    StudentSubject, EmailLog, SubjectSchedule, EnrollmentRequest, Adviser, Course, Instructor, Section, PasswordResetToken, AbsenceEvidence, FeatureSuggestion, Question, GameSession, QuestionFolder, QuizAttempt, QuizViolation, UserActiveSession, CrossDeviceQuizState, StudentQuestionOrder, BirthdayMessage
)
from .models import CalendarEvent
from .forms import FeatureSuggestionForm
from .email_utils import send_attendance_email, resend_email, send_emails_bulk

# Get Manila timezone
MANILA_TZ = pytz.timezone('Asia/Manila')

# Logger
logger = logging.getLogger(__name__)

# Cache key for SystemSettings
SETTINGS_CACHE_KEY = 'system_settings'
SETTINGS_CACHE_TIMEOUT = 300  # 5 minutes

def get_cached_settings():
    """Get SystemSettings with caching for better performance"""
    settings = cache.get(SETTINGS_CACHE_KEY)
    if settings is None:
        settings = SystemSettings.get_settings()
        cache.set(SETTINGS_CACHE_KEY, settings, SETTINGS_CACHE_TIMEOUT)
    return settings

def invalidate_settings_cache():
    """Invalidate SystemSettings cache when settings are updated"""
    cache.delete(SETTINGS_CACHE_KEY)


def get_client_ip(request):
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def invalidate_previous_sessions(user, current_session_key=None):
    """
    Invalidate all previous active sessions for a user.
    This enforces single sign-on - only one active session per user.
    
    Args:
        user: The User object
        current_session_key: The current session key to keep active (optional)
    """
    try:
        # Get all active sessions for this user
        active_sessions = UserActiveSession.objects.filter(
            user=user,
            is_active=True
        )
        
        # Exclude the current session if provided
        if current_session_key:
            active_sessions = active_sessions.exclude(session_key=current_session_key)
        
        # Invalidate each session
        for user_session in active_sessions:
            try:
                # Delete the Django session
                session = Session.objects.filter(session_key=user_session.session_key).first()
                if session:
                    session.delete()
                    logger.info(f"Deleted previous session {user_session.session_key} for user {user.username}")
                
                # Mark user session as inactive
                user_session.is_active = False
                user_session.save()
            except Exception as e:
                logger.error(f"Error invalidating session {user_session.session_key}: {str(e)}")
        
        logger.info(f"Invalidated {active_sessions.count()} previous session(s) for user {user.username}")
    except Exception as e:
        logger.error(f"Error in invalidate_previous_sessions for user {user.username}: {str(e)}")


def create_user_session(request, user):
    """
    Create a new UserActiveSession record for tracking.
    
    Args:
        request: The HTTP request object
        user: The User object
    """
    try:
        # Get session key
        session_key = request.session.session_key
        
        # Ensure session key exists
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        
        # Get client information
        ip_address = get_client_ip(request)
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]  # Limit length
        
        # Create or update the session record
        user_session, created = UserActiveSession.objects.update_or_create(
            session_key=session_key,
            defaults={
                'user': user,
                'ip_address': ip_address,
                'user_agent': user_agent,
                'is_active': True,
            }
        )
        
        action = "Created" if created else "Updated"
        logger.info(f"{action} active session for user {user.username} with key {session_key[:8]}...")
        
        return user_session
    except Exception as e:
        logger.error(f"Error creating user session for {user.username}: {str(e)}")
        return None


def get_active_year_label(request=None):
    """
    Determine which academic year label to use for filtering. Optionally accepts
    a `year` query parameter; falls back to current settings.
    """
    try:
        if request:
            year_param = request.GET.get('year', '').strip()
            if year_param:
                return year_param
    except Exception:
        pass
    return get_cached_settings().current_academic_year


def filter_current_year_attendance(queryset, request=None):
    """Filter an Attendance queryset to the active academic year and non-archived records."""
    year_label = get_active_year_label(request)
    return queryset.filter(academic_year=year_label, is_archived=False)


def _forward_attendance_payload(payload):
    """Synchronously forward attendance payload to configured remote hosts.

    This helper is intentionally simple: it tries each host and logs failures.
    It is run in a background thread by `send_attendance_to_hosts_async`.
    """
    hosts = getattr(django_settings, 'ATTENDANCE_SAVE_HOSTS', []) or []
    timeout = getattr(django_settings, 'ATTENDANCE_FORWARD_TIMEOUT', 2)
    if not hosts or not requests:
        return
    headers = {'Content-Type': 'application/json'}
    for host in hosts:
        try:
            requests.post(host, json=payload, headers=headers, timeout=timeout)
        except Exception as e:
            logger.warning(f"Failed to forward attendance to {host}: {e}")


def send_attendance_to_hosts_async(payload):
    """Fire-and-forget forwarder using a daemon thread."""
    try:
        t = threading.Thread(target=_forward_attendance_payload, args=(payload,), daemon=True)
        t.start()
    except Exception as e:
        logger.warning(f"Failed to start forwarder thread: {e}")

def run_async(func, *args, **kwargs):
    """Run a callable in a daemon thread to avoid blocking the request."""
    try:
        t = threading.Thread(target=func, args=args, kwargs=kwargs, daemon=True)
        t.start()
    except Exception as e:
        try:
            name = getattr(func, '__name__', str(func))
        except Exception:
            name = 'unknown'
        logger.warning(f"Failed to start async task {name}: {e}")

def mask_email(email):
    """
    Mask email address for security - shows first 3 letters of local part,
    then asterisks, followed by @domain.
    Example: vincenthaber21@gmail.com -> vin****@gmail.com
    """
    if not email or '@' not in email:
        return email
    
    local_part, domain = email.split('@', 1)
    
    if len(local_part) <= 3:
        # If local part is 3 chars or less, show all
        masked_local = local_part + '****'
    else:
        # Show first 3 chars + asterisks
        masked_local = local_part[:3] + '****'
    
    return f"{masked_local}@{domain}"

def make_aware_datetime(date, time):
    """Create a timezone-aware datetime in Manila timezone from date and time objects"""
    naive_dt = datetime.combine(date, time)
    return MANILA_TZ.localize(naive_dt)

def get_manila_now():
    """Get current time in Manila timezone"""
    return timezone.now().astimezone(MANILA_TZ)

def get_user_accessible_courses(user):
    """
    Get courses that a user can access based on their role.
    Returns queryset of Course objects.
    - Superuser/Staff: All active courses
    - Adviser: Courses assigned to the adviser
    - Student: Student's enrolled course only
    - Others: Empty queryset
    """
    if user.is_superuser or user.is_staff:
        return Course.objects.filter(is_active=True)
    elif hasattr(user, 'adviser_profile'):
        adviser = user.adviser_profile
        return adviser.courses.filter(is_active=True)
    elif hasattr(user, 'student_profile'):
        student = user.student_profile
        if student.course:
            return Course.objects.filter(id=student.course.id, is_active=True)
        return Course.objects.none()
    return Course.objects.none()

def filter_by_user_courses(queryset, user, course_field='course'):
    """
    Filter a queryset to only include records accessible by the user based on their courses.
    For Student queryset, use course_field='course'
    For Subject queryset, use course_field='course'
    """
    accessible_courses = get_user_accessible_courses(user)
    if user.is_superuser or user.is_staff:
        # Superuser/staff can see all
        return queryset
    elif accessible_courses.exists():
        # Filter by accessible courses
        return queryset.filter(**{f'{course_field}__in': accessible_courses})
    else:
        # No accessible courses, return empty queryset
        return queryset.none()

def filter_subjects_by_user(user):
    """
    Filter subjects based on user role:
    - Admin/Staff: All subjects
    - Adviser: Subjects they created, subjects their assigned students are enrolled in, OR subjects taught by their assigned instructors.
    - Others: Empty queryset
    Returns a filtered Subject queryset.
    """
    subjects = Subject.objects.all()
    if user.is_superuser or user.is_staff:
        # Admin/staff can see all subjects
        return subjects
    elif hasattr(user, 'adviser_profile'):
        # Advisers see subjects they created OR subjects their assigned students are enrolled in
        adviser = user.adviser_profile
        adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
        # Get subjects where students are enrolled
        enrolled_subject_ids = StudentSubject.objects.filter(
            student_id__in=adviser_student_ids
        ).values_list('subject_id', flat=True).distinct()
        # Combine: subjects created by adviser OR subjects their students are enrolled in OR subjects taught by their instructors
        return subjects.filter(
            Q(adviser=adviser) | Q(id__in=enrolled_subject_ids) | Q(instructor__adviser=adviser)
        ).distinct()
    else:
        # Other users see no subjects (unless they're students - handled separately)
        return subjects.none()

def filter_instructors_by_user(user):
    """
    Filter instructors based on user role:
    - Admin/Staff: All instructors
    - Adviser: Only instructors assigned to them
    - Others: Empty queryset
    Returns a filtered Instructor queryset.
    """
    instructors = Instructor.objects.all()
    if user.is_superuser or user.is_staff:
        # Admin/staff can see all instructors
        return instructors
    elif hasattr(user, 'adviser_profile'):
        # Advisers only see instructors assigned to them
        return instructors.filter(adviser=user.adviser_profile)
    else:
        # Other users see no instructors
        return instructors.none()

def filter_by_adviser_students(queryset, user, student_field='student'):
    """
    Filter a queryset to include records for students assigned to the adviser.
    For Attendance queryset, use student_field='student'
    For StudentSubject queryset, use student_field='student'
    - Admin/Staff: All records
    - Adviser: Records for students assigned to them (regardless of subject ownership)
    - Others: Filtered by accessible courses
    """
    if user.is_superuser or user.is_staff:
        # Superuser/staff can see all
        return queryset
    elif hasattr(user, 'adviser_profile'):
        # Advisers can see all data for their assigned students
        adviser = user.adviser_profile
        adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
        return queryset.filter(**{f'{student_field}__in': adviser_student_ids})
    else:
        # Other users filter by accessible courses
        accessible_courses = get_user_accessible_courses(user)
        if accessible_courses.exists():
            return queryset.filter(**{f'{student_field}__course__in': accessible_courses})
        else:
            return queryset.none()

def is_subject_currently_active(subject, attendance_date, attendance_time, settings=None):
    """
    Check if a subject is currently active (for auto-selection purposes).
    This function determines if a class is in session RIGHT NOW, using only:
    - Early attendance grace period before class start
    - Actual class end time (NOT extended by late_attendance_minutes)
    - Timeout window (minutes before class end)
    
    This ensures that the "time-out allowed" setting doesn't affect which subject is considered active.
    
    Returns a tuple: (is_active: bool, schedule: SubjectSchedule or None)
    """
    if settings is None:
        settings = SystemSettings.get_settings()
    
    # If time validation is disabled, consider subject active
    if not settings.enable_time_validation:
        return True, None
    
    # Check if the date is within the active semester period
    if settings.semester_start_date and settings.semester_end_date:
        if attendance_date < settings.semester_start_date or attendance_date > settings.semester_end_date:
            return False, None
    
    # Get the day of week for the attendance date
    day_of_week = attendance_date.weekday()
    
    # First check for specific date schedules
    date_schedules = SubjectSchedule.objects.filter(
        subject=subject,
        date=attendance_date
    ).order_by('time_start')
    
    if date_schedules.exists():
        schedules = date_schedules
    else:
        # Check for weekly schedules (day of week)
        schedules = SubjectSchedule.objects.filter(
            subject=subject,
            day_of_week=day_of_week,
            date__isnull=True
        ).order_by('time_start')
    
    # Convert attendance_time to datetime for accurate comparison
    attendance_datetime = make_aware_datetime(attendance_date, attendance_time)
    
    if schedules.exists():
        # Check against schedules for this date/day
        for schedule in schedules:
            # Calculate the active window:
            # Start: schedule.time_start - early_attendance_minutes
            # End: schedule.time_end (actual end time, no late grace period)
            start_datetime = make_aware_datetime(attendance_date, schedule.time_start)
            early_start_dt = start_datetime - timedelta(minutes=settings.early_attendance_minutes)
            
            end_datetime = make_aware_datetime(attendance_date, schedule.time_end)
            
            # Check if current time is within the active window
            if early_start_dt <= attendance_datetime <= end_datetime:
                return True, schedule
        
        return False, None
    
    # No schedule found - check subject's general schedule as fallback
    if subject.schedule_time_start and subject.schedule_time_end:
        class_start = subject.schedule_time_start
        class_end = subject.schedule_time_end
        
        start_datetime = make_aware_datetime(attendance_date, class_start)
        end_datetime = make_aware_datetime(attendance_date, class_end)
        early_start_dt = start_datetime - timedelta(minutes=settings.early_attendance_minutes)
        
        # Check if within active window (no late grace period)
        if early_start_dt <= attendance_datetime <= end_datetime:
            return True, None
    
    return False, None

def get_exact_active_schedule(subject, attendance_date, attendance_time, settings=None):
    """
    Strictly determine if a subject has a schedule active at the exact time.
    - Matches only schedules where start <= time <= end (no grace periods)
    - Prefers date-specific schedules; falls back to weekly schedules for the same weekday
    - Does not consider subject-level general times or any grace settings

    Returns the matching SubjectSchedule or None.
    """
    if settings is None:
        settings = get_cached_settings()

    # If time validation is disabled globally, allow any schedule match
    if not settings.enable_time_validation:
        # Still require an actual schedule record if present
        # Try date-specific first
        day_of_week = attendance_date.weekday()
        date_schedules = SubjectSchedule.objects.filter(subject=subject, date=attendance_date).order_by('time_start')
        if date_schedules.exists():
            schedules = date_schedules
        else:
            schedules = SubjectSchedule.objects.filter(subject=subject, day_of_week=day_of_week, date__isnull=True).order_by('time_start')
        attendance_datetime = make_aware_datetime(attendance_date, attendance_time)
        for schedule in schedules:
            start_dt = make_aware_datetime(attendance_date, schedule.time_start)
            end_dt = make_aware_datetime(attendance_date, schedule.time_end)
            if start_dt <= attendance_datetime <= end_dt:
                return schedule
        return None

    # Strict semester boundaries if configured
    settings_obj = SystemSettings.get_settings()
    if settings_obj.semester_start_date and settings_obj.semester_end_date:
        if attendance_date < settings_obj.semester_start_date or attendance_date > settings_obj.semester_end_date:
            return None

    # Determine schedules for date or weekday
    day_of_week = attendance_date.weekday()
    date_schedules = SubjectSchedule.objects.filter(subject=subject, date=attendance_date).order_by('time_start')
    if date_schedules.exists():
        schedules = date_schedules
    else:
        schedules = SubjectSchedule.objects.filter(subject=subject, day_of_week=day_of_week, date__isnull=True).order_by('time_start')

    attendance_datetime = make_aware_datetime(attendance_date, attendance_time)
    for schedule in schedules:
        start_dt = make_aware_datetime(attendance_date, schedule.time_start)
        end_dt = make_aware_datetime(attendance_date, schedule.time_end)
        # Strict window: no grace; inclusive bounds
        if start_dt <= attendance_datetime <= end_dt:
            return schedule

    # No exact schedule match
    return None


def get_active_schedule_with_grace(subject, attendance_date, attendance_time, settings=None):
    """
    Determine if a subject has a schedule active at the given time WITH grace periods.
    - Applies early_attendance_minutes before class start
    - Applies late_attendance_minutes after class end
    - Prefers date-specific schedules; falls back to weekly schedules for the same weekday
    
    This function should be used for attendance scanning to allow students to scan
    during the configured late attendance window.

    Returns the matching SubjectSchedule or None.
    """
    if settings is None:
        settings = get_cached_settings()

    # If time validation is disabled globally, allow any schedule match
    if not settings.enable_time_validation:
        # Still require an actual schedule record if present
        # Try date-specific first
        day_of_week = attendance_date.weekday()
        date_schedules = SubjectSchedule.objects.filter(subject=subject, date=attendance_date).order_by('time_start')
        if date_schedules.exists():
            schedules = date_schedules
        else:
            schedules = SubjectSchedule.objects.filter(subject=subject, day_of_week=day_of_week, date__isnull=True).order_by('time_start')
        attendance_datetime = make_aware_datetime(attendance_date, attendance_time)
        for schedule in schedules:
            start_dt = make_aware_datetime(attendance_date, schedule.time_start)
            end_dt = make_aware_datetime(attendance_date, schedule.time_end)
            # Apply grace periods even when validation is disabled
            early_start_dt = start_dt - timedelta(minutes=settings.early_attendance_minutes)
            late_end_dt = end_dt + timedelta(minutes=settings.late_attendance_minutes)
            if early_start_dt <= attendance_datetime <= late_end_dt:
                return schedule
        return None

    # Strict semester boundaries if configured
    settings_obj = SystemSettings.get_settings()
    if settings_obj.semester_start_date and settings_obj.semester_end_date:
        if attendance_date < settings_obj.semester_start_date or attendance_date > settings_obj.semester_end_date:
            return None

    # Determine schedules for date or weekday
    day_of_week = attendance_date.weekday()
    date_schedules = SubjectSchedule.objects.filter(subject=subject, date=attendance_date).order_by('time_start')
    if date_schedules.exists():
        schedules = date_schedules
    else:
        schedules = SubjectSchedule.objects.filter(subject=subject, day_of_week=day_of_week, date__isnull=True).order_by('time_start')

    attendance_datetime = make_aware_datetime(attendance_date, attendance_time)
    for schedule in schedules:
        start_dt = make_aware_datetime(attendance_date, schedule.time_start)
        end_dt = make_aware_datetime(attendance_date, schedule.time_end)
        # Apply grace periods: early_attendance_minutes before start, late_attendance_minutes after end
        early_start_dt = start_dt - timedelta(minutes=settings.early_attendance_minutes)
        late_end_dt = end_dt + timedelta(minutes=settings.late_attendance_minutes)
        if early_start_dt <= attendance_datetime <= late_end_dt:
            return schedule

    # No schedule match even with grace periods
    return None

def validate_attendance_time(subject, attendance_date, attendance_time, settings=None):
    """
    Validate if attendance is allowed at the given date and time.
    
    Returns a tuple: (is_valid: bool, error_message: str, schedule: SubjectSchedule or None)
    """
    if settings is None:
        settings = SystemSettings.get_settings()
    
    # If time validation is disabled, allow all attendance
    if not settings.enable_time_validation:
        return True, None, None
    
    # VALIDATION 1: Check if the date is within the active semester period
    if settings.semester_start_date and settings.semester_end_date:
        if attendance_date < settings.semester_start_date:
            return False, f"Attendance not allowed. The semester has not started yet. Semester starts on {settings.semester_start_date.strftime('%B %d, %Y')}.", None
        
        if attendance_date > settings.semester_end_date:
            return False, f"Attendance not allowed. The semester has ended. Semester ended on {settings.semester_end_date.strftime('%B %d, %Y')}.", None
    
    # Use the actual attendance_time as-is for validation
    # Don't normalize here - use precise time for accurate boundary checking
    # Normalization should only happen when storing to database
    
    # Get the day of week for the attendance date (0=Monday, 6=Sunday)
    day_of_week = attendance_date.weekday()
    day_name = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][day_of_week]
    
    # First check for specific date schedules (for backward compatibility)
    date_schedules = SubjectSchedule.objects.filter(
        subject=subject,
        date=attendance_date
    ).order_by('time_start')
    
    if date_schedules.exists():
        schedules = date_schedules
    else:
        # Check for weekly schedules (day of week)
        # Look for schedules where date is NULL (weekly) and day_of_week matches exactly
        schedules = SubjectSchedule.objects.filter(
            subject=subject,
            day_of_week=day_of_week,
            date__isnull=True
        ).order_by('time_start')
    
    # Convert attendance_time to datetime for accurate comparison
    attendance_datetime = make_aware_datetime(attendance_date, attendance_time)
    
    if schedules.exists():
        # Check against schedules for this date/day
        valid_schedule = None
        
        for schedule in schedules:
            # Calculate valid time window with grace periods using datetime for accurate comparison
            # Start time: schedule.time_start - early_attendance_minutes
            start_datetime = make_aware_datetime(attendance_date, schedule.time_start)
            early_start_dt = start_datetime - timedelta(minutes=settings.early_attendance_minutes)
            
            # End time: schedule.time_end + late_attendance_minutes
            end_datetime = make_aware_datetime(attendance_date, schedule.time_end)
            late_end_dt = end_datetime + timedelta(minutes=settings.late_attendance_minutes)
            
            # Compare using datetime to avoid time wrapping issues
            # Make sure attendance_datetime falls within the valid window (inclusive on both ends)
            if early_start_dt <= attendance_datetime <= late_end_dt:
                valid_schedule = schedule
                break
        
        if valid_schedule:
            return True, None, valid_schedule
        else:
            # Format schedule details for error message
            schedule_details = []
            for schedule in schedules:
                # Show actual schedule time from database with grace periods
                actual_start = schedule.time_start.strftime('%I:%M %p')
                actual_end = schedule.time_end.strftime('%I:%M %p')
                
                # Calculate and show valid time window
                start_dt = make_aware_datetime(attendance_date, schedule.time_start)
                end_dt = make_aware_datetime(attendance_date, schedule.time_end)
                early_start_dt = start_dt - timedelta(minutes=settings.early_attendance_minutes)
                late_end_dt = end_dt + timedelta(minutes=settings.late_attendance_minutes)
                
                valid_start = early_start_dt.time().strftime('%I:%M %p')
                valid_end = late_end_dt.time().strftime('%I:%M %p')
                
                schedule_details.append(f"{actual_start} - {actual_end} (Valid: {valid_start} - {valid_end})")
            
            schedule_details_str = " | ".join(schedule_details)
            return False, f"Attendance not allowed at this time for {day_name} ({attendance_date.strftime('%Y-%m-%d')}). Valid time window: {schedule_details_str}.", None
    
    # No schedule found for this specific date/day - strict validation
    # Check if subject has any schedules at all
    all_schedules = SubjectSchedule.objects.filter(
        subject=subject,
        date__isnull=True
    ).exclude(day_of_week__isnull=True)
    
    if all_schedules.exists():
        # Show which days have schedules
        scheduled_days = []
        for schedule in all_schedules:
            day_name_sched = dict(SubjectSchedule.DAY_CHOICES).get(schedule.day_of_week, 'Unknown')
            if day_name_sched not in scheduled_days:
                scheduled_days.append(day_name_sched)
        
        scheduled_days_str = ", ".join(sorted(scheduled_days))
        return False, f"No schedule found for {subject.code} on {day_name} ({attendance_date.strftime('%Y-%m-%d')}). Available schedules: {scheduled_days_str}. Please add a schedule for {day_name} or edit the subject to add schedules.", None
    else:
        # Check if subject has general schedule times as last resort fallback
        if subject.schedule_time_start and subject.schedule_time_end:
            # Use general schedule as fallback
            class_start = subject.schedule_time_start
            class_end = subject.schedule_time_end
            
            # Calculate valid time window with grace periods using datetime for accurate comparison
            start_datetime = make_aware_datetime(attendance_date, class_start)
            end_datetime = make_aware_datetime(attendance_date, class_end)
            early_start_dt = start_datetime - timedelta(minutes=settings.early_attendance_minutes)
            late_end_dt = end_datetime + timedelta(minutes=settings.late_attendance_minutes)
            
            # Compare using datetime to avoid time wrapping issues
            if early_start_dt <= attendance_datetime <= late_end_dt:
                return True, None, None
            else:
                # Show actual schedule time from database
                actual_start = subject.schedule_time_start.strftime('%I:%M %p')
                actual_end = subject.schedule_time_end.strftime('%I:%M %p')
                valid_start = early_start_dt.time().strftime('%I:%M %p')
                valid_end = late_end_dt.time().strftime('%I:%M %p')
                return False, f"Attendance not allowed at this time for {day_name}. Schedule: {actual_start} - {actual_end} (Valid: {valid_start} - {valid_end}).", None
        else:
            # No schedules at all
            return False, f"No schedule found for {subject.code} on {day_name} ({attendance_date.strftime('%Y-%m-%d')}). Please add schedules for this subject in the admin panel or subject management page.", None

# Authentication Views
def login_view(request):
    if request.user.is_authenticated:
        # Check if user is a student
        if hasattr(request.user, 'student_profile'):
            return redirect('student_dashboard')
        # Check if user is an adviser (not staff/admin and has assigned students)
        if not (request.user.is_staff or request.user.is_superuser):
            if hasattr(request.user, 'adviser_profile'):
                has_assigned_students = Student.objects.filter(adviser=request.user.adviser_profile).exists()
                if has_assigned_students:
                    return redirect('adviser_features')
        return redirect('dashboard')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        # If authentication failed, try to find user by employee_id
        if user is None:
            try:
                # Check if the input matches an adviser's employee_id
                adviser = Adviser.objects.get(employee_id=username)
                if adviser.user:
                    # Try to authenticate with the linked user's username
                    user = authenticate(request, username=adviser.user.username, password=password)
            except Adviser.DoesNotExist:
                pass
        
        if user is not None:
            # SINGLE SIGN-ON ENFORCEMENT:
            # Invalidate all previous sessions for this user
            invalidate_previous_sessions(user)
            
            # Allow login
            login(request, user)
            
            # Create new session tracking record
            create_user_session(request, user)
            
            # Check if user is a student and redirect accordingly
            if hasattr(user, 'student_profile'):
                messages.success(request, f"Welcome, {user.student_profile.name}!")
                return redirect('student_dashboard')
            # Check if user is an adviser (not staff/admin and has assigned students)
            elif not (user.is_staff or user.is_superuser):
                if hasattr(user, 'adviser_profile'):
                    has_assigned_students = Student.objects.filter(adviser=user.adviser_profile).exists()
                    adviser_name = user.adviser_profile.name
                    if has_assigned_students:
                        messages.success(request, f"Welcome, {adviser_name}!")
                        return redirect('scan')
                    else:
                        messages.success(request, f"Welcome, {adviser_name}!")
                        return redirect('dashboard')
                else:
                    messages.success(request, f"Welcome, {user.get_full_name() or user.username}!")
                    return redirect('dashboard')
            else:
                # Admin/Staff user
                messages.success(request, f"Welcome, {user.get_full_name() or user.username}!")
                return redirect('dashboard')
        else:
            messages.error(request, "Invalid username/employee ID or password.")
    
    return render(request, 'attendance/login.html')

@login_required
def logout_view(request):
    # Mark session as inactive before logging out
    try:
        session_key = request.session.session_key
        if session_key:
            UserActiveSession.objects.filter(
                session_key=session_key,
                is_active=True
            ).update(is_active=False)
            logger.info(f"Marked session {session_key[:8]}... as inactive for user {request.user.username}")
    except Exception as e:
        logger.error(f"Error marking session inactive during logout: {str(e)}")
    
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('login')

def forgot_password_view(request):
    """Handle forgot password requests"""
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        
        if not email:
            messages.error(request, "Please enter your email address.")
            return render(request, 'attendance/forgot_password.html')
        
        try:
            # Find users by email (allow multiple users with same email)
            users = User.objects.filter(email__iexact=email)

            if not users.exists():
                # Don't reveal whether an account exists for security
                messages.success(
                    request,
                    "If an account with that email exists, a password reset link has been sent."
                )
                return redirect('login')
            else:
                any_sent = False
                send_failed = False
                user_names = []
                
                for user in users:
                    try:
                        # Generate password reset token per user
                        reset_token = PasswordResetToken.generate_token(user)

                        # Create reset link
                        reset_url = request.build_absolute_uri(
                            reverse('reset_password', args=[reset_token.token])
                        )

                        # Prepare email content
                        email_subject = "Password Reset Request - DMMMSU Attendance Monitor"
                        email_body = f"""
Hello {user.get_full_name() or user.username},

You have requested to reset your password for your DMMMSU Attendance Monitor account.

Please click the following link to reset your password:
{reset_url}

This link will expire in 24 hours. If you did not request this password reset, please ignore this email.

If you have any concerns, please contact the system administrator.

Best regards,
DMMMSU Attendance Monitor System
"""

                        # Send email for this user
                        try:
                            email_message = EmailMessage(
                                subject=email_subject,
                                body=email_body,
                                from_email=django_settings.DEFAULT_FROM_EMAIL,
                                to=[email],
                            )
                            email_message.send(fail_silently=False)
                            any_sent = True
                            user_names.append(user.get_full_name() or user.username)
                        except Exception as e:
                            logger.error(f"Failed to send password reset email to {email} for user {user.id}: {str(e)}")
                            send_failed = True
                    except Exception as e:
                        logger.error(f"Failed to create password reset token for user {getattr(user, 'id', 'unknown')}: {e}")
                        send_failed = True

                # Inform the requester without revealing account existence
                if any_sent:
                    messages.success(
                        request,
                        "If an account with that email exists, a password reset link has been sent. Please check your inbox (and spam folder)."
                    )
                    # Store user names in session for display
                    request.session['password_reset_email'] = email
                    request.session['password_reset_users'] = user_names
                    return render(request, 'attendance/forgot_password_confirmation.html', {
                        'email': email,
                        'user_names': user_names
                    })
                elif send_failed:
                    messages.error(
                        request,
                        "Failed to send password reset email. Please try again later or contact the administrator."
                    )
                    return render(request, 'attendance/forgot_password.html')
            
        except User.DoesNotExist:
            # Don't reveal whether email exists or not (security best practice)
            messages.success(
                request,
                "If an account with that email exists, a password reset link has been sent."
            )
            return redirect('login')
        except Exception as e:
            logger.error(f"Error in forgot_password_view: {str(e)}")
            messages.error(request, "An error occurred. Please try again later.")
            return render(request, 'attendance/forgot_password.html')
    
    return render(request, 'attendance/forgot_password.html')

def reset_password_view(request, token):
    """Handle password reset with token"""
    try:
        # Find the token
        reset_token = PasswordResetToken.objects.get(token=token)
        
        # Check if token is valid
        if not reset_token.is_valid():
            messages.error(request, "This password reset link has expired or has already been used. Please request a new one.")
            return redirect('forgot_password')
        
        if request.method == 'POST':
            password = request.POST.get('password')
            password_confirm = request.POST.get('password_confirm')
            
            # Validate passwords
            if not password or not password_confirm:
                messages.error(request, "Please fill in all password fields.")
                return render(request, 'attendance/reset_password.html', {'token': token, 'valid': True})
            
            if password != password_confirm:
                messages.error(request, "Passwords do not match.")
                return render(request, 'attendance/reset_password.html', {'token': token, 'valid': True})
            
            if len(password) < 8:
                messages.error(request, "Password must be at least 8 characters long.")
                return render(request, 'attendance/reset_password.html', {'token': token, 'valid': True})
            
            # Set new password
            user = reset_token.user
            user.set_password(password)
            user.save()
            
            # Mark token as used
            reset_token.mark_as_used()
            
            messages.success(request, "Your password has been reset successfully. You can now login with your new password.")
            return redirect('login')
        
        # GET request - show reset form
        return render(request, 'attendance/reset_password.html', {'token': token, 'valid': True})
        
    except PasswordResetToken.DoesNotExist:
        messages.error(request, "Invalid password reset link. Please request a new one.")
        return redirect('forgot_password')
    except Exception as e:
        logger.error(f"Error in reset_password_view: {str(e)}")
        messages.error(request, "An error occurred. Please try again.")
        return redirect('forgot_password')

# Dashboard
@login_required
def dashboard(request):
    # Cache static counts for 5 minutes, but refresh today's attendance more frequently
    cache_key_static = f'dashboard_static_counts_{request.user.id}'
    # Use Manila timezone for 'today' so attendance recorded in Manila timezone
    cache_key_today = f'dashboard_today_{get_manila_now().date()}_{request.user.id}'
    
    static_data = cache.get(cache_key_static)
    if static_data is None:
        # Filter by user's accessible courses
        accessible_courses = get_user_accessible_courses(request.user)
        
        # Filter students: For advisers, show only students assigned to them
        if request.user.is_superuser or request.user.is_staff:
            students_qs = Student.objects.all()
        elif hasattr(request.user, 'adviser_profile'):
            # Advisers only see their own assigned students
            students_qs = Student.objects.filter(adviser=request.user.adviser_profile)
            # Also filter by accessible courses for additional security
            if accessible_courses.exists():
                students_qs = students_qs.filter(course__in=accessible_courses)
            else:
                students_qs = students_qs.none()
        else:
            students_qs = filter_by_user_courses(Student.objects.all(), request.user)
        
        # Filter subjects by adviser first, then by courses
        subjects_qs = filter_subjects_by_user(request.user)
        subjects_qs = filter_by_user_courses(subjects_qs.filter(is_active=True), request.user, course_field='course')
        
        # Filter instructors by user
        instructors_qs = filter_instructors_by_user(request.user)
        
        static_data = {
            'total_students': students_qs.count(),
            'total_subjects': subjects_qs.count(),
            'total_instructors': instructors_qs.filter(is_active=True).count(),
        }
        cache.set(cache_key_static, static_data, 300)  # 5 minutes
    
    today_data = cache.get(cache_key_today)
    if today_data is None:
        today = get_manila_now().date()
        # Filter attendance by user's own data
        attendance_qs = filter_current_year_attendance(Attendance.objects.filter(date=today), request)
        # Use the new helper function to filter by adviser's students
        attendance_qs = filter_by_adviser_students(attendance_qs, request.user, student_field='student')
        
        today_data = {
            'present_today': attendance_qs.filter(status='PRESENT').count(),
            'absent_today': attendance_qs.filter(status='ABSENT').count(),
            'late_today': attendance_qs.filter(status='LATE').count(),
        }
        cache.set(cache_key_today, today_data, 60)  # 1 minute for today's data
    
    settings = SystemSettings.get_settings()
    
    # Get pending enrollment requests count
    # For staff/superuser, show all pending. For advisers, show requests for subjects where instructor belongs to this adviser
    if request.user.is_staff or request.user.is_superuser:
        pending_enrollments = EnrollmentRequest.objects.filter(status='PENDING').count()
    else:
        if hasattr(request.user, 'adviser_profile'):
            # Advisers see enrollment requests only for subjects where instructor belongs to this adviser
            adviser = request.user.adviser_profile
            pending_enrollments = EnrollmentRequest.objects.filter(
                status='PENDING',
                subject__instructor__adviser=adviser
            ).count()
        else:
            pending_enrollments = 0
    
    # Get instructors list for display
    instructors_qs = filter_instructors_by_user(request.user).filter(is_active=True).select_related('adviser').order_by('name')
    
    context = {
        'total_students': static_data['total_students'],
        'total_subjects': static_data['total_subjects'],
        'total_instructors': static_data['total_instructors'],
        'present_today': today_data['present_today'],
        'absent_today': today_data['absent_today'],
        'late_today': today_data['late_today'],
        'last_sync': settings.last_sync,
        'user': request.user,
        'pending_enrollments': pending_enrollments,
        'instructors': instructors_qs,
    }
    return render(request, 'attendance/dashboard.html', context)

# Student Management
@login_required
def student_list(request):
    # Handle POST actions on the student list page (e.g., mark student absent)
    if request.method == 'POST':
        action = request.POST.get('action')
        # Support AJAX detection
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json'

        if action == 'make_absent':
            student_id = request.POST.get('student_id')
            try:
                student = Student.objects.get(id=int(student_id))
            except (Student.DoesNotExist, ValueError, TypeError):
                msg = 'Student not found.'
                messages.error(request, msg)
                if is_ajax:
                    return JsonResponse({'success': False, 'error': msg}, status=404)
                return redirect('student_list')

            # Security check: ensure user can access this student
            accessible_courses = get_user_accessible_courses(request.user)
            if not (request.user.is_superuser or request.user.is_staff):
                if not hasattr(request.user, 'adviser_profile'):
                    if student.course not in accessible_courses:
                        msg = "You don't have permission to mark this student absent."
                        messages.error(request, msg)
                        if is_ajax:
                            return JsonResponse({'success': False, 'error': msg}, status=403)
                        return redirect('student_list')

            # Mark absent for each subject the student is enrolled in for today
            today = get_manila_now().date()
            
            # Check if there are any holiday/no-class events on this date
            holiday_events = CalendarEvent.objects.filter(
                date=today,
                event_type='holiday'
            )
            
            # Check if there's a global holiday (no subject specified)
            has_global_holiday = holiday_events.filter(subject__isnull=True).exists()
            
            if has_global_holiday:
                msg = f"Cannot mark {student.name} absent. There is a holiday/no-class event on {today.strftime('%B %d, %Y')}."
                messages.error(request, msg)
                if is_ajax:
                    return JsonResponse({'success': False, 'error': msg}, status=400)
                return redirect('student_list')
            
            student_subjects = StudentSubject.objects.filter(student=student).select_related('subject')
            # If specific subject IDs were provided from the form, filter to those only
            subject_ids = request.POST.getlist('subject_ids')
            if subject_ids:
                try:
                    subject_ids = [int(s) for s in subject_ids if s]
                    student_subjects = student_subjects.filter(subject__id__in=subject_ids)
                except ValueError:
                    # ignore invalid ids and proceed with full list
                    pass
            
            created_count = 0
            updated_count = 0
            skipped_count = 0
            skipped_subjects = []
            
            with transaction.atomic():
                for ss in student_subjects:
                    # Check if there's a holiday event for this specific subject
                    subject_holiday = holiday_events.filter(subject=ss.subject).exists()
                    
                    if subject_holiday:
                        skipped_count += 1
                        skipped_subjects.append(ss.subject.code)
                        continue
                    
                    attendance, created = Attendance.objects.get_or_create(
                        student=student,
                        subject=ss.subject,
                        date=today,
                        schedule=None,
                        defaults={
                            'time_in': None,
                            'status': 'ABSENT',
                            'notes': f"Marked absent by {request.user.get_full_name() or request.user.username}"
                        }
                    )
                    if created:
                        created_count += 1
                    else:
                        # If existing attendance is not already marked ABSENT, update it
                        if attendance.status != 'ABSENT':
                            attendance.status = 'ABSENT'
                            attendance.time_in = None
                            attendance.time_out = None
                            note_prefix = f"Marked absent by {request.user.get_full_name() or request.user.username}"
                            if attendance.notes:
                                attendance.notes = attendance.notes + "\n" + note_prefix
                            else:
                                attendance.notes = note_prefix
                            attendance.save(update_fields=['status', 'time_in', 'time_out', 'notes'])
                            updated_count += 1

            total_changed = created_count + updated_count
            if total_changed > 0:
                msg = f"Marked {student.name} absent for {total_changed} subject(s)."
                if skipped_count > 0:
                    msg += f" Skipped {skipped_count} subject(s) with holiday/no-class events: {', '.join(skipped_subjects)}."
                messages.success(request, msg)
            elif skipped_count > 0:
                msg = f"No absences marked. All {skipped_count} subject(s) have holiday/no-class events: {', '.join(skipped_subjects)}."
                messages.warning(request, msg)
            else:
                msg = f"No changes made. {student.name} already has attendance records for today."
                messages.info(request, msg)

            if is_ajax:
                return JsonResponse({'success': True, 'message': msg})

            # Preserve query params if present when redirecting back
            redirect_url = reverse('student_list')
            section_filter = request.POST.get('section', '')
            course_filter = request.POST.get('course', '')
            search_query = request.POST.get('search', '')
            search_by = request.POST.get('search_by', '')
            params = []
            adviser_filter = request.POST.get('adviser', '')
            if adviser_filter: params.append(f'adviser={adviser_filter}')
            if section_filter:
                params.append(f'section={section_filter}')
            if course_filter:
                params.append(f'course={course_filter}')
            if search_query:
                params.append(f'search={search_query}')
            if search_by and search_by != 'all':
                params.append(f'search_by={search_by}')
            if params:
                redirect_url += '?' + '&'.join(params)
            return redirect(redirect_url)
        elif action == 'bulk_mark_attendance':
            status = request.POST.get('status')
            subject_id = request.POST.get('subject_id')

            if not status or not subject_id:
                messages.error(request, "Status and subject are required for bulk action.")
                return redirect('student_list')

            try:
                subject = Subject.objects.get(id=int(subject_id))
            except (Subject.DoesNotExist, ValueError):
                messages.error(request, "Invalid subject selected.")
                return redirect('student_list')

            # Security check for subject access
            is_authorized = False
            if request.user.is_superuser or request.user.is_staff:
                is_authorized = True
            elif hasattr(request.user, 'adviser_profile'):
                adviser = request.user.adviser_profile
                if subject.instructor and subject.instructor.adviser == adviser:
                    is_authorized = True

            if not is_authorized:
                messages.error(request, "You do not have permission to perform this action on the selected subject.")
                return redirect('student_list')

            # Re-apply filters from POST to get the list of students to update
            search_query = request.POST.get('search', '').strip()
            search_by = request.POST.get('search_by', 'all')
            course_filter = request.POST.get('course', '')
            section_filter = request.POST.get('section', '')
            adviser_filter = request.POST.get('adviser', '')

            if request.user.is_superuser or request.user.is_staff:
                students_to_update = Student.objects.all()
            elif hasattr(request.user, 'adviser_profile'):
                students_to_update = Student.objects.filter(adviser=request.user.adviser_profile)
            else:
                students_to_update = filter_by_user_courses(Student.objects.all(), request.user)

            if search_query:
                if search_by == 'all':
                    students_to_update = students_to_update.filter(
                        Q(name__icontains=search_query) | Q(rfid_id__icontains=search_query) |
                        Q(student_id__icontains=search_query) | Q(course__code__icontains=search_query) |
                        Q(course__name__icontains=search_query) | Q(section__code__icontains=search_query) |
                        Q(section__name__icontains=search_query) | Q(email__icontains=search_query)
                    )
                elif search_by == 'name': students_to_update = students_to_update.filter(name__icontains=search_query)
                elif search_by == 'rfid_id': students_to_update = students_to_update.filter(rfid_id__icontains=search_query)
                elif search_by == 'student_id': students_to_update = students_to_update.filter(student_id__icontains=search_query)
                elif search_by == 'course': students_to_update = students_to_update.filter(Q(course__code__icontains=search_query) | Q(course__name__icontains=search_query))
                elif search_by == 'section': students_to_update = students_to_update.filter(Q(section__code__icontains=search_query) | Q(section__name__icontains=search_query))
                elif search_by == 'email': students_to_update = students_to_update.filter(email__icontains=search_query)

            if adviser_filter:
                try:
                    students_to_update = students_to_update.filter(adviser_id=int(adviser_filter))
                except (ValueError, TypeError):
                    students_to_update = students_to_update.filter(adviser__name__icontains=adviser_filter)

            if course_filter:
                try: students_to_update = students_to_update.filter(course_id=int(course_filter))
                except (ValueError, TypeError): students_to_update = students_to_update.filter(Q(course__code__icontains=course_filter) | Q(course__name__icontains=course_filter))
            
            if section_filter:
                try: students_to_update = students_to_update.filter(section_id=int(section_filter))
                except (ValueError, TypeError): students_to_update = students_to_update.filter(Q(section__code__iexact=section_filter) | Q(section__name__icontains=section_filter))

            enrolled_student_ids = StudentSubject.objects.filter(subject=subject).values_list('student_id', flat=True)
            target_students = students_to_update.filter(id__in=enrolled_student_ids)

            # Determine schedule context for today for the selected subject
            now_dt = get_manila_now()
            today = now_dt.date()
            now_time = now_dt.time()
            day_of_week = today.weekday()
            schedules_today = SubjectSchedule.objects.filter(subject=subject, date=today).order_by('time_start')
            if not schedules_today.exists():
                schedules_today = SubjectSchedule.objects.filter(
                    subject=subject, date__isnull=True, day_of_week=day_of_week
                ).order_by('time_start')

            selected_schedule = None
            if schedules_today.exists():
                covering = None
                upcoming = None
                last_slot = None
                for sch in schedules_today:
                    if sch.time_start <= now_time <= sch.time_end:
                        covering = sch
                        break
                    if now_time < sch.time_start and upcoming is None:
                        upcoming = sch
                    last_slot = sch
                selected_schedule = covering or upcoming or last_slot

            def build_present_defaults():
                if selected_schedule:
                    ti = selected_schedule.time_start
                    to = selected_schedule.time_end if now_time >= selected_schedule.time_end else None
                    return {'status': 'PRESENT', 'time_in': ti, 'time_out': to}
                if getattr(subject, 'schedule_time_start', None) and getattr(subject, 'schedule_time_end', None):
                    ti = subject.schedule_time_start
                    to = subject.schedule_time_end if now_time >= subject.schedule_time_end else None
                    return {'status': 'PRESENT', 'time_in': ti, 'time_out': to}
                return {'status': 'PRESENT'}
            updated_count, created_count, absent_count, present_count = 0, 0, 0, 0

            with transaction.atomic():
                for student in target_students:
                    # If status is ABSENT, force all to absent
                    if status == 'ABSENT':
                        defaults = {
                            'status': 'ABSENT',
                            'time_in': None,
                            'time_out': None
                        }
                        obj, created = Attendance.objects.update_or_create(
                            student=student,
                            subject=subject,
                            date=today,
                            schedule=None,
                            defaults=defaults
                        )
                        absent_count += 1
                    # If status requests to force present, override to PRESENT for everyone
                    elif status == 'PRESENT_FORCE':
                        defaults = build_present_defaults()
                        obj, created = Attendance.objects.update_or_create(
                            student=student,
                            subject=subject,
                            date=today,
                            schedule=None,
                            defaults=defaults
                        )
                        present_count += 1
                    else:
                        # Auto-mode: Check if student already has an attendance record with time_in
                        existing_attendance = Attendance.objects.filter(
                            student=student,
                            subject=subject,
                            date=today,
                            schedule__isnull=True
                        ).first()
                        
                        # Determine actual status based on whether student timed in
                        if existing_attendance and existing_attendance.time_in:
                            # Student has timed in - mark as PRESENT
                            defaults = {
                                'status': 'PRESENT',
                                'time_in': existing_attendance.time_in  # Preserve original time_in
                            }
                            
                            # Auto-apply time_out if class/schedule has ended
                            if existing_attendance.time_out:
                                # Already has time_out, preserve it
                                defaults['time_out'] = existing_attendance.time_out
                            else:
                                # No time_out yet - check if we should auto-set based on schedule
                                auto_timeout = None
                                if selected_schedule and now_time >= selected_schedule.time_end:
                                    auto_timeout = selected_schedule.time_end
                                elif getattr(subject, 'schedule_time_start', None) and getattr(subject, 'schedule_time_end', None):
                                    if now_time >= subject.schedule_time_end:
                                        auto_timeout = subject.schedule_time_end
                                
                                if auto_timeout:
                                    defaults['time_out'] = auto_timeout
                            
                            present_count += 1
                        else:
                            # Student did NOT time in - mark as ABSENT
                            defaults = {
                                'status': 'ABSENT',
                                'time_in': None,
                                'time_out': None
                            }
                            absent_count += 1
                        obj, created = Attendance.objects.update_or_create(
                            student=student,
                            subject=subject,
                            date=today,
                            schedule=None,
                            defaults=defaults
                        )

                    if created:
                        created_count += 1
                    else:
                        updated_count += 1
            
            if status == 'ABSENT':
                messages.success(
                    request, 
                    f"Bulk action completed: {absent_count} student(s) marked ABSENT. "
                    f"Total: {created_count} created, {updated_count} updated."
                )
            else:
                messages.success(
                    request,
                    (
                        "Bulk action completed: "
                        + (f"{present_count} marked PRESENT. " if status == 'PRESENT_FORCE' else f"{present_count} marked PRESENT (timed in), ")
                        + f"{absent_count} marked ABSENT" + (" (did not time in). " if status != 'PRESENT_FORCE' else ". ")
                        + f"Total: {created_count} created, {updated_count} updated."
                    )
                )
            return redirect(request.get_full_path())
    # Get search parameters
    search_query = request.GET.get('search', '').strip()
    search_by = request.GET.get('search_by', 'all')  # all, name, rfid_id, student_id, course, email, section
    course_filter = request.GET.get('course', '')
    section_filter = request.GET.get('section', '')
    adviser_filter = request.GET.get('adviser', '')
    
    # Determine if we should apply course filtering or adviser-based filtering
    # If user is an adviser and filtering by their own name/ID, show their students regardless of course
    current_user_is_adviser = hasattr(request.user, 'adviser_profile')
    current_adviser_id = None
    if current_user_is_adviser:
        current_adviser_id = request.user.adviser_profile.id
    
    if request.user.is_superuser or request.user.is_staff:
        students = Student.objects.all()
    elif hasattr(request.user, 'adviser_profile'):
        students = Student.objects.filter(adviser=request.user.adviser_profile)
    else:
        students = filter_by_user_courses(Student.objects.all(), request.user)
    
    # Apply search query based on selected search type
    if search_query:
        if search_by == 'all':
            # Search across all fields (Note: adviser name intentionally excluded from 'all' search)
            students = students.filter(
                Q(name__icontains=search_query) |
                Q(rfid_id__icontains=search_query) |
                Q(student_id__icontains=search_query) |
                Q(course__code__icontains=search_query) |
                Q(course__name__icontains=search_query) |
                Q(section__code__icontains=search_query) |
                Q(section__name__icontains=search_query) |
                Q(email__icontains=search_query)
            )
        elif search_by == 'name':
            students = students.filter(name__icontains=search_query)
        elif search_by == 'rfid_id':
            students = students.filter(rfid_id__icontains=search_query)
        elif search_by == 'student_id':
            students = students.filter(student_id__icontains=search_query)
        elif search_by == 'course':
            students = students.filter(
                Q(course__code__icontains=search_query) |
                Q(course__name__icontains=search_query)
            )
        elif search_by == 'section':
            students = students.filter(
                Q(section__code__icontains=search_query) |
                Q(section__name__icontains=search_query)
            )
        elif search_by == 'email':
            students = students.filter(email__icontains=search_query)
        elif search_by == 'section':
            students = students.filter(
                Q(section__code__icontains=search_query) | Q(section__name__icontains=search_query)
            )
    
    # Apply additional filters
    if course_filter:
        try:
            course_id = int(course_filter)
            students = students.filter(course_id=course_id)
        except (ValueError, TypeError):
            students = students.filter(
                Q(course__code__icontains=course_filter) |
                Q(course__name__icontains=course_filter)
            )
    
    if section_filter:
        try:
            students = students.filter(section_id=int(section_filter))
        except (ValueError, TypeError):
            # If not an ID, try to find by code or name
            students = students.filter(
                Q(section__code__iexact=section_filter) | Q(section__name__icontains=section_filter)
            )
    
    if adviser_filter:
        try:
            adviser_id = int(adviser_filter)
            students = students.filter(adviser_id=adviser_id)
        except (ValueError, TypeError):
            students = students.filter(adviser__name__icontains=adviser_filter)
    
    # Get unique values for filter dropdowns
    # For the add student modal, match the logic from student_add view
    # Advisers see all courses and all advisers (full access)
    if request.user.is_superuser or request.user.is_staff:
        all_courses = Course.objects.filter(is_active=True).order_by('code')
        all_advisers = Adviser.objects.all().order_by('name')
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers have full access to all courses and all advisers
        all_courses = Course.objects.filter(is_active=True).order_by('code')
        all_advisers = Adviser.objects.all().order_by('name')
    else:
        # For other users, use accessible courses
        accessible_courses = get_user_accessible_courses(request.user)
        all_courses = accessible_courses.order_by('code')
        if accessible_courses.exists():
            all_advisers = Adviser.objects.filter(courses__in=accessible_courses).distinct().order_by('name')
        else:
            all_advisers = Adviser.objects.none()
    
    # For the filter dropdowns on the page, use accessible courses
    accessible_courses = get_user_accessible_courses(request.user)
    
    # Subjects for adviser bulk actions
    subjects_for_adviser = Subject.objects.none()
    if request.user.is_staff or request.user.is_superuser:
        subjects_for_adviser = Subject.objects.filter(is_active=True)
    elif hasattr(request.user, 'adviser_profile'):
        subjects_for_adviser = filter_subjects_by_user(request.user)

    if request.user.is_superuser or request.user.is_staff or hasattr(request.user, 'adviser_profile'):
        # Admin/staff/adviser: show all active courses
        filter_courses = Course.objects.filter(is_active=True).order_by('code')
    else:
        # Non-staff: limit to accessible courses
        filter_courses = accessible_courses.order_by('code')

    # Get all active sections for the filter dropdown
    filter_sections = Section.objects.filter(is_active=True).order_by('code')
    
    total_count = students.count()
    
    # Check if we need to highlight a specific student (from URL parameter)
    highlight_student_id = request.GET.get('highlight')
    
    paginator = Paginator(students, 25)
    page_number = request.GET.get('page')
    
    # If highlighting a student, find which page they're on
    if highlight_student_id:
        try:
            highlight_student = Student.objects.get(id=int(highlight_student_id))
            # Check if the student is in the filtered queryset
            student_position = list(students.values_list('id', flat=True)).index(highlight_student.id) if highlight_student.id in students.values_list('id', flat=True) else None
            if student_position is not None:
                # Calculate which page the student is on (0-indexed position / items per page + 1)
                page_number = (student_position // 25) + 1
        except (Student.DoesNotExist, ValueError, TypeError):
            pass
    
    page_obj = paginator.get_page(page_number)
    
    # Calculate absence counts for students on current page
    student_ids = [s.id for s in page_obj]
    absence_counts = {}
    if student_ids:
        attendance_qs = filter_current_year_attendance(Attendance.objects.filter(
            student_id__in=student_ids,
            status='ABSENT'
        ), request).values('student_id').annotate(absent_count=Count('id'))
        for item in attendance_qs:
            absence_counts[item['student_id']] = item['absent_count']
    
    # Annotate each student with their absence count
    for student in page_obj:
        student.absence_count = absence_counts.get(student.id, 0)
    
    sections = Section.objects.filter(is_active=True).order_by('code')
    
    # Get current user's adviser ID if they are an adviser
    current_adviser_id = None
    if hasattr(request.user, 'adviser_profile'):
        current_adviser_id = request.user.adviser_profile.id
    
    # Build query string for preserving filters in edit links
    query_parts = []
    if adviser_filter:
        query_parts.append(f'adviser={adviser_filter}')
    if section_filter:
        query_parts.append(f'section={section_filter}')
    if course_filter:
        query_parts.append(f'course={course_filter}')
    if search_query:
        query_parts.append(f'search={search_query}')
    if search_by and search_by != 'all':
        query_parts.append(f'search_by={search_by}')
    query_string = '&'.join(query_parts) if query_parts else ''
    if query_string:
        query_string = '?' + query_string
    
    context = {
        'students': page_obj,
        'search_query': search_query,
        'search_by': search_by,
        'course_filter': course_filter,
        'section_filter': section_filter,
        'adviser_filter': adviser_filter,
        'current_adviser_id': current_adviser_id,  # Current user's adviser ID for auto-selection
        'total_count': total_count,
        'all_courses': all_courses,  # All courses for add modal
        'all_advisers': all_advisers,  # All advisers for add modal
        'filter_courses': filter_courses,  # Filtered courses for filter dropdown
        'filter_sections': filter_sections,
        'sections': sections,
        'subjects_for_adviser': subjects_for_adviser,
        'query_string': query_string,  # Query string for edit links
    }
    return render(request, 'attendance/student_list.html', context)

@login_required
def student_add(request):
    if request.method == 'POST':
        # Check if this is an AJAX request
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json'
        
        try:
            adviser_id = request.POST.get('adviser', '')
            adviser_obj = None
            if adviser_id:
                try:
                    adviser_obj = Adviser.objects.get(id=int(adviser_id))
                except (Adviser.DoesNotExist, ValueError):
                    pass
            
            # Get course object
            course_id = request.POST.get('course', '')
            course_obj = None
            if course_id:
                try:
                    course_obj = Course.objects.get(id=int(course_id), is_active=True)
                    # Security check: ensure user can assign to this course
                    # Advisers can assign students to any active course
                    if not (request.user.is_superuser or request.user.is_staff):
                        if not hasattr(request.user, 'adviser_profile'):
                            # For other users (not advisers), check accessible courses
                            accessible_courses = get_user_accessible_courses(request.user)
                            if course_obj not in accessible_courses:
                                error_msg = "You don't have permission to assign students to this course."
                                messages.error(request, error_msg)
                                if is_ajax:
                                    return JsonResponse({'success': False, 'error': error_msg}, status=403)
                                return redirect('student_add')
                except (Course.DoesNotExist, ValueError):
                    error_msg = "Invalid course selected."
                    messages.error(request, error_msg)
                    if is_ajax:
                        return JsonResponse({'success': False, 'error': error_msg}, status=400)
                    return redirect('student_add')
            else:
                error_msg = "Course is required."
                messages.error(request, error_msg)
                if is_ajax:
                    return JsonResponse({'success': False, 'error': error_msg}, status=400)
                return redirect('student_add')
            
            # Get section object
            section_id = request.POST.get('section', '')
            section_obj = None
            if section_id:
                try:
                    section_obj = Section.objects.get(id=int(section_id), is_active=True)
                except (Section.DoesNotExist, ValueError):
                    error_msg = "Invalid section selected."
                    messages.error(request, error_msg)
                    if is_ajax:
                        return JsonResponse({'success': False, 'error': error_msg}, status=400)
                    return redirect('student_add')
            else:
                # Default to first active section if none selected
                section_obj = Section.objects.filter(is_active=True).first()
                if not section_obj:
                    error_msg = "No active sections available. Please create a section first."
                    messages.error(request, error_msg)
                    if is_ajax:
                        return JsonResponse({'success': False, 'error': error_msg}, status=400)
                    return redirect('section_add')
            
            student = Student.objects.create(
                rfid_id=request.POST.get('rfid_id'),
                student_id=request.POST.get('student_id', ''),
                name=request.POST.get('name'),
                course=course_obj,
                section=section_obj,
                year=request.POST.get('year', '1'),
                email=request.POST.get('email'),
                adviser=adviser_obj,
            )
            
            # Send confirmation email to the student
            try:
                email_subject = "Welcome to Attendance RFID Monitoring System"
                masked_email = mask_email(student.email)
                email_body = f"""Dear {student.name},

Welcome! You have been successfully added to the Attendance RFID Monitoring System.

Your account details:
- Name: {student.name}
- Email: {masked_email}
- RFID ID: {student.rfid_id}
- Student ID: {student.student_id if student.student_id else 'Not provided'}
- Course: {student.course.name if student.course else 'Not assigned'}
- Section: {student.get_section_display() if student.section else 'Not assigned'}
- Adviser: {student.adviser.name if student.adviser else 'Not assigned'}

You can now use your RFID card to track your attendance in the system.

If you have any questions, please contact your adviser or system administrator.

Thank you!

Best regards,
Attendance RFID Monitoring System"""
                
                send_attendance_email(
                    student=student,
                    email_to=student.email,
                    subject=email_subject,
                    message_body=email_body,
                    email_type='CUSTOM',
                    silent=False
                )
                messages.success(request, f"Student {student.name} added successfully! Confirmation email sent to {student.email}.")
            except Exception as email_error:
                # Log email error but don't fail student creation
                logger.error(f"Failed to send confirmation email to {student.email}: {str(email_error)}")
                messages.success(request, f"Student {student.name} added successfully! However, the confirmation email could not be sent.")
            
            # Preserve adviser filter if present in GET parameters
            redirect_url = reverse('student_list')
            adviser_filter = request.GET.get('adviser', '')
            if adviser_filter:
                redirect_url += f'?adviser={adviser_filter}'
            
            # Return JSON response for AJAX requests
            if is_ajax:
                return JsonResponse({
                    'success': True,
                    'message': f"Student {student.name} added successfully! Confirmation email sent to {student.email}.",
                    'redirect_url': redirect_url
                })
            
            return redirect(redirect_url)
        except Exception as e:
            error_msg = f"Error adding student: {str(e)}"
            messages.error(request, error_msg)
            logger.error(f"Error in student_add: {str(e)}", exc_info=True)
            
            # Return JSON response for AJAX requests on error
            is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json'
            if is_ajax:
                return JsonResponse({'success': False, 'error': error_msg}, status=500)
    
    # Get accessible courses and advisers for the form
    # Advisers have full access to all courses and all advisers
    default_course_id = None
    if request.user.is_superuser or request.user.is_staff:
        all_courses = Course.objects.filter(is_active=True).order_by('code')
        advisers = Adviser.objects.all().order_by('name')
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers have full access to all courses and all advisers
        all_courses = Course.objects.filter(is_active=True).order_by('code')
        advisers = Adviser.objects.all().order_by('name')
        # Auto-select if adviser has only one assigned course
        adviser = request.user.adviser_profile
        adviser_courses = adviser.courses.filter(is_active=True)
        if adviser_courses.count() == 1:
            default_course_id = adviser_courses.first().id
    else:
        # For other users, use restrictive filtering
        accessible_courses = get_user_accessible_courses(request.user)
        all_courses = accessible_courses.order_by('code')
        if accessible_courses.exists():
            advisers = Adviser.objects.filter(courses__in=accessible_courses).distinct().order_by('name')
        else:
            advisers = Adviser.objects.none()
    
    sections = Section.objects.filter(is_active=True).order_by('code')
    
    return render(request, 'attendance/student_form.html', {
        'action': 'Add', 
        'advisers': advisers,
        'courses': all_courses,
        'sections': sections,
        'default_course_id': default_course_id,
    })

@login_required
def student_edit(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    
    # Security check: ensure user can access this student
    # Advisers have full access to all students
    accessible_courses = get_user_accessible_courses(request.user)
    if not (request.user.is_superuser or request.user.is_staff):
        # Advisers can access all students, so skip course check for them
        if not hasattr(request.user, 'adviser_profile'):
            if student.course not in accessible_courses:
                messages.error(request, "You don't have permission to edit this student.")
                return redirect('student_list')
    
    # Get query parameters to preserve filters (from GET or POST)
    query_params = {}
    if request.method == 'GET':
        # Preserve query parameters from the edit page URL
        for key in ['adviser', 'course', 'search', 'search_by', 'page']:
            if key in request.GET:
                query_params[key] = request.GET.get(key)
    elif request.method == 'POST':
        # Get query parameters from hidden form fields or referrer
        for key in ['adviser', 'course', 'search', 'search_by', 'page']:
            if key in request.POST:
                query_params[key] = request.POST.get(key)
    
    if request.method == 'POST':
        try:
            student.rfid_id = request.POST.get('rfid_id')
            student.student_id = request.POST.get('student_id', '')
            student.name = request.POST.get('name')
            student.year = request.POST.get('year', '1')
            
            # Get section object
            section_id = request.POST.get('section', '')
            if section_id:
                try:
                    section_obj = Section.objects.get(id=int(section_id), is_active=True)
                    student.section = section_obj
                except (Section.DoesNotExist, ValueError):
                    messages.error(request, "Invalid section selected.")
                    return redirect('student_edit', student_id=student_id)
            else:
                messages.error(request, "Section is required.")
                return redirect('student_edit', student_id=student_id)
            
            # Get course object
            course_id = request.POST.get('course', '')
            if course_id:
                try:
                    course_obj = Course.objects.get(id=int(course_id), is_active=True)
                    # Security check: ensure user can assign to this course
                    # Advisers have full access to assign students to any active course
                    if not (request.user.is_superuser or request.user.is_staff):
                        if not hasattr(request.user, 'adviser_profile'):
                            if course_obj not in accessible_courses:
                                messages.error(request, "You don't have permission to assign students to this course.")
                                return redirect('student_edit', student_id=student_id)
                    student.course = course_obj
                except (Course.DoesNotExist, ValueError):
                    messages.error(request, "Invalid course selected.")
                    return redirect('student_edit', student_id=student_id)
            else:
                messages.error(request, "Course is required.")
                return redirect('student_edit', student_id=student_id)
            
            student.email = request.POST.get('email')
            adviser_id = request.POST.get('adviser', '')
            adviser_obj = None
            if adviser_id:
                try:
                    adviser_obj = Adviser.objects.get(id=int(adviser_id))
                except (Adviser.DoesNotExist, ValueError):
                    pass
            student.adviser = adviser_obj
            student.save()
            messages.success(request, f"Student {student.name} updated successfully!")
            
            # Preserve query parameters in redirect
            redirect_url = reverse('student_list')
            if query_params:
                query_string = '&'.join([f'{k}={v}' for k, v in query_params.items() if v])
                if query_string:
                    redirect_url += f'?{query_string}'
            
            return redirect(redirect_url)
        except Exception as e:
            messages.error(request, f"Error updating student: {str(e)}")
    
    # Get accessible courses and advisers for the form
    # Advisers have full access to all courses and all advisers
    default_course_id = None
    if request.user.is_superuser or request.user.is_staff:
        all_courses = Course.objects.filter(is_active=True).order_by('code')
        advisers = Adviser.objects.all().order_by('name')
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers have full access to all courses and all advisers
        all_courses = Course.objects.filter(is_active=True).order_by('code')
        advisers = Adviser.objects.all().order_by('name')
        # Auto-select if adviser has only one assigned course and student doesn't have one yet
        adviser = request.user.adviser_profile
        adviser_courses = adviser.courses.filter(is_active=True)
        if adviser_courses.count() == 1 and not student.course:
            default_course_id = adviser_courses.first().id
    else:
        all_courses = accessible_courses.order_by('code')
        if accessible_courses.exists():
            advisers = Adviser.objects.filter(courses__in=accessible_courses).distinct().order_by('name')
        else:
            advisers = Adviser.objects.none()
    
    sections = Section.objects.filter(is_active=True).order_by('code')
    
    # Build query string for cancel link and hidden fields
    query_string = ''
    if query_params:
        query_string = '&'.join([f'{k}={v}' for k, v in query_params.items() if v])
        if query_string:
            query_string = '?' + query_string
    
    return render(request, 'attendance/student_form.html', {
        'student': student, 
        'action': 'Edit', 
        'advisers': advisers,
        'courses': all_courses,
        'sections': sections,
        'default_course_id': default_course_id,
        'query_params': query_params,
        'query_string': query_string,
    })

@login_required
def student_delete(request, student_id):
    # Get query parameters to preserve filters
    query_params = {}
    if request.method == 'POST':
        # Get query parameters from hidden form fields
        for key in ['adviser', 'course', 'search', 'search_by', 'page']:
            if key in request.POST:
                query_params[key] = request.POST.get(key)
    
    if request.method == 'POST':
        student = get_object_or_404(Student, id=student_id)
        student_name = student.name
        student.delete()
        messages.success(request, f"Student {student_name} deleted successfully!")
    
    # Preserve query parameters in redirect
    redirect_url = reverse('student_list')
    if query_params:
        query_string = '&'.join([f'{k}={v}' for k, v in query_params.items() if v])
        if query_string:
            redirect_url += f'?{query_string}'
    
    return redirect(redirect_url)

@login_required
def student_import_csv(request):
    if request.method == 'POST':
        if 'csv_file' in request.FILES:
            try:
                csv_file = request.FILES['csv_file']
                decoded_file = csv_file.read().decode('utf-8').splitlines()
                reader = csv.DictReader(decoded_file)
                
                imported = 0
                errors = []
                
                for idx, row in enumerate(reader, start=2):
                    try:
                        if not row.get('rfid_id') or not row.get('name'):
                            errors.append(f"Row {idx}: Missing required fields")
                            continue
                        adviser_name = row.get('adviser', '').strip()
                        adviser_obj = None
                        if adviser_name:
                            # Try to find adviser by name or email
                            try:
                                adviser_obj = Adviser.objects.filter(
                                    Q(name__iexact=adviser_name) | Q(email__iexact=adviser_name)
                                ).first()
                            except Exception:
                                pass
                        
                        # Get course by code or name
                        course_code = row.get('course', '').strip()
                        course_obj = None
                        if course_code:
                            try:
                                course_obj = Course.objects.filter(
                                    Q(code__iexact=course_code) | Q(name__iexact=course_code)
                                ).first()
                                if not course_obj:
                                    errors.append(f"Row {idx}: Course '{course_code}' not found")
                                    continue
                                # Security check: ensure user can assign to this course
                                accessible_courses = get_user_accessible_courses(request.user)
                                if not (request.user.is_superuser or request.user.is_staff):
                                    if course_obj not in accessible_courses:
                                        errors.append(f"Row {idx}: No permission to assign to course '{course_code}'")
                                        continue
                            except Exception as e:
                                errors.append(f"Row {idx}: Error finding course: {str(e)}")
                                continue
                        else:
                            errors.append(f"Row {idx}: Course is required")
                            continue
                        
                        Student.objects.get_or_create(
                            rfid_id=row.get('rfid_id', '').strip(),
                            defaults={
                                'student_id': row.get('student_id', '').strip(),
                                'name': row.get('name', '').strip(),
                                'course': course_obj,
                                'year': row.get('year', '1').strip(),
                                'email': row.get('email', '').strip(),
                                'adviser': adviser_obj,
                            }
                        )
                        imported += 1
                    except Exception as e:
                        errors.append(f"Row {idx}: {str(e)}")
                
                messages.success(request, f"Imported {imported} students successfully!")
                if errors:
                    messages.warning(request, f"Some errors occurred: {len(errors)} rows failed.")
            except Exception as e:
                messages.error(request, f"Error importing CSV: {str(e)}")
        else:
            messages.error(request, "No CSV file provided.")
    
    return redirect('student_list')

@login_required
def student_export_csv(request):
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="students_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['RFID ID', 'Student ID', 'Name', 'Course Code', 'Course Name', 'Section', 'Year', 'Email', 'Adviser'])
    
    # Filter students using the same logic as student_list view
    if request.user.is_superuser or request.user.is_staff:
        # Admin/staff can see all students
        students = Student.objects.all()
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers see their assigned students
        adviser = request.user.adviser_profile
        accessible_courses = get_user_accessible_courses(request.user)
        if accessible_courses.exists():
            # Include students from accessible courses OR assigned to this adviser
            students = Student.objects.filter(
                Q(course__in=accessible_courses) | Q(adviser=adviser)
            ).distinct()
        else:
            # If no accessible courses, show only adviser's students
            students = Student.objects.filter(adviser=adviser)
    else:
        # Other users filter by accessible courses
        students = filter_by_user_courses(Student.objects.all(), request.user)
    
    # Write data rows
    for student in students:
        writer.writerow([
            student.rfid_id or '',
            student.student_id or '',
            student.name or '',
            student.course.code if student.course else '',
            student.course.name if student.course else '',
            student.section.name if student.section else '',
            student.get_year_display() if student.year else '',
            student.email or '',
            student.adviser.name if student.adviser else '',
        ])
    
    return response

@login_required
def send_student_summary_pdf_to_adviser(request):
    """
    Send PDF summary to adviser organized by:
    1. Section
    2. Student (within each section)
    3. Subjects (for each student)
    """
    academic_year = request.POST.get('academic_year', '').strip()
    semester = request.POST.get('semester', '').strip()

    if request.method != 'POST':
        messages.error(request, "Invalid request method.")
        return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")

    if not (request.user.is_staff or request.user.is_superuser or hasattr(request.user, 'adviser_profile')):
        messages.error(request, "You don't have permission to send summary PDFs.")
        return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")

    if not REPORTLAB_AVAILABLE:
        messages.error(request, "PDF generator not available. Please install reportlab to enable PDF export.")
        return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")

    adviser = request.user.adviser_profile if hasattr(request.user, 'adviser_profile') else None
    recipient_email = None
    if adviser and getattr(adviser, 'email', None):
        recipient_email = adviser.email
    elif request.user.email:
        recipient_email = request.user.email

    if not recipient_email:
        messages.error(request, "No recipient email found for adviser.")
        return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")

    # Get enrollments with section information
    enrollments = StudentSubject.objects.filter(
        academic_year=academic_year,
        semester=semester
    ).select_related('student', 'student__course', 'student__section', 'subject')

    # Filter by adviser if not staff/superuser
    if hasattr(request.user, 'adviser_profile') and not (request.user.is_staff or request.user.is_superuser):
        enrollments = enrollments.filter(student__adviser=request.user.adviser_profile)
    
    # Exclude self if user is also a student
    if hasattr(request.user, 'student_profile'):
        enrollments = enrollments.exclude(student=request.user.student_profile)

    # Group by section, then by student
    section_data = {}
    for enrollment in enrollments:
        student = enrollment.student
        section = student.section
        section_key = section.code if section else 'No Section'
        section_name = section.name if section else 'No Section'
        
        if section_key not in section_data:
            section_data[section_key] = {
                'section_name': section_name,
                'students': {}
            }
        
        if student.id not in section_data[section_key]['students']:
            section_data[section_key]['students'][student.id] = {
                'student': student,
                'subjects': []
            }
        
        # Add subject details
        section_data[section_key]['students'][student.id]['subjects'].append({
            'code': enrollment.subject.code,
            'name': enrollment.subject.name,
            'subject_id': enrollment.subject.id
        })

    # Sort sections and students
    sorted_sections = sorted(section_data.items(), key=lambda x: x[0])
    
    # Calculate attendance for each student's subjects
    for section_key, section_info in sorted_sections:
        sorted_students = sorted(section_info['students'].items(), key=lambda x: x[1]['student'].name)
        section_info['students'] = sorted_students
        
        for student_id, student_info in sorted_students:
            for subject in student_info['subjects']:
                # Get attendance stats for this student-subject pair
                atts = Attendance.objects.filter(
                    student_id=student_id,
                    subject_id=subject['subject_id']
                )
                subject['present'] = atts.filter(status='PRESENT').count()
                subject['absent'] = atts.filter(status='ABSENT').count()
                subject['late'] = atts.filter(status='LATE').count()
                subject['total'] = atts.count()

    # Generate PDF
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    def draw_header(c, y, title_suffix=""):
        """Helper function to draw page header"""
        title = "Student Attendance Summary by Section" + title_suffix
        subtitle = f"AY: {academic_year or 'All'}  |  Semester: {semester or 'All'}"
        recip_line = f"Adviser: {adviser.name if adviser else (request.user.get_full_name() or request.user.username)}"
        
        c.setFont("Helvetica-Bold", 14)
        c.drawString(0.75*inch, y, title)
        y -= 16
        c.setFont("Helvetica", 9)
        c.drawString(0.75*inch, y, subtitle)
        y -= 12
        c.drawString(0.75*inch, y, recip_line)
        y -= 20
        return y

    y = height - 0.75*inch
    y = draw_header(c, y)
    
    grand_totals = {'present': 0, 'absent': 0, 'late': 0, 'records': 0}
    
    for section_key, section_info in sorted_sections:
        section_name = section_info['section_name']
        students_list = section_info['students']
        
        # Check if we need a new page for section header
        if y < 2*inch:
            c.showPage()
            y = height - 0.75*inch
            y = draw_header(c, y, " (cont.)")
        
        # Section Header
        c.setFillColor(colors.HexColor('#2563eb'))
        c.rect(0.5*inch, y-14, width-1*inch, 18, fill=True, stroke=False)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(0.65*inch, y-10, f"Section: {section_name}")
        c.setFillColor(colors.black)
        y -= 24
        
        for student_id, student_info in students_list:
            student = student_info['student']
            subjects = student_info['subjects']
            
            # Check if we need a new page
            needed_space = 30 + (len(subjects) * 14) + 10  # student header + subjects + spacing
            if y < needed_space + 1*inch:
                c.showPage()
                y = height - 0.75*inch
                y = draw_header(c, y, " (cont.)")
                # Redraw section header on new page
                c.setFillColor(colors.HexColor('#2563eb'))
                c.rect(0.5*inch, y-14, width-1*inch, 18, fill=True, stroke=False)
                c.setFillColor(colors.white)
                c.setFont("Helvetica-Bold", 11)
                c.drawString(0.65*inch, y-10, f"Section: {section_name}")
                c.setFillColor(colors.black)
                y -= 24
            
            # Student Header
            c.setFont("Helvetica-Bold", 10)
            student_text = f"{student.name}"
            if student.student_id:
                student_text += f" (ID: {student.student_id})"
            if student.course:
                student_text += f" - {student.course.code}"
            c.drawString(0.75*inch, y, student_text)
            y -= 16
            
            # Subject table headers
            c.setFont("Helvetica-Bold", 8)
            c.drawString(1*inch, y, "Subject Code")
            c.drawString(2.2*inch, y, "Subject Name")
            c.drawString(4.8*inch, y, "Present")
            c.drawString(5.5*inch, y, "Absent")
            c.drawString(6.1*inch, y, "Late")
            c.drawString(6.6*inch, y, "Total")
            y -= 10
            c.setStrokeColor(colors.grey)
            c.line(1*inch, y, 7*inch, y)
            y -= 4
            
            # Subject rows
            c.setFont("Helvetica", 8)
            student_totals = {'present': 0, 'absent': 0, 'late': 0, 'records': 0}
            
            for subject in subjects:
                c.drawString(1*inch, y, subject['code'])
                # Truncate subject name if too long
                subj_name = subject['name']
                if len(subj_name) > 35:
                    subj_name = subj_name[:32] + "..."
                c.drawString(2.2*inch, y, subj_name)
                c.drawRightString(5.2*inch, y, str(subject['present']))
                c.drawRightString(5.85*inch, y, str(subject['absent']))
                c.drawRightString(6.4*inch, y, str(subject['late']))
                c.drawRightString(6.9*inch, y, str(subject['total']))
                y -= 12
                
                student_totals['present'] += subject['present']
                student_totals['absent'] += subject['absent']
                student_totals['late'] += subject['late']
                student_totals['records'] += subject['total']
            
            # Student subtotal
            c.setFont("Helvetica-Bold", 8)
            c.drawString(1*inch, y, "Student Total:")
            c.drawRightString(5.2*inch, y, str(student_totals['present']))
            c.drawRightString(5.85*inch, y, str(student_totals['absent']))
            c.drawRightString(6.4*inch, y, str(student_totals['late']))
            c.drawRightString(6.9*inch, y, str(student_totals['records']))
            y -= 18
            
            grand_totals['present'] += student_totals['present']
            grand_totals['absent'] += student_totals['absent']
            grand_totals['late'] += student_totals['late']
            grand_totals['records'] += student_totals['records']
    
    # Grand totals
    if y < 1.5*inch:
        c.showPage()
        y = height - 0.75*inch
        y = draw_header(c, y, " (cont.)")
    
    y -= 10
    c.setStrokeColor(colors.black)
    c.line(0.5*inch, y, 7.5*inch, y)
    y -= 16
    c.setFont("Helvetica-Bold", 11)
    c.drawString(0.75*inch, y, "GRAND TOTALS:")
    c.drawRightString(5.2*inch, y, str(grand_totals['present']))
    c.drawRightString(5.85*inch, y, str(grand_totals['absent']))
    c.drawRightString(6.4*inch, y, str(grand_totals['late']))
    c.drawRightString(6.9*inch, y, str(grand_totals['records']))

    c.showPage()
    c.save()
    pdf_data = buffer.getvalue()
    buffer.close()

    subject_line = f"Student Attendance Summary by Section - {academic_year or 'All AY'} - {semester or 'All Semesters'}"
    body = (
        "Hello,\n\n"
        f"Please find attached the attendance summary organized by section, student, and subjects for {academic_year or 'all academic years'} - {semester or 'all semesters'}.\n\n"
        "The report is organized as follows:\n"
        "1. Students grouped by their sections\n"
        "2. Each student's enrolled subjects\n"
        "3. Attendance statistics (present/absent/late) for each subject\n\n"
        f"This report was generated by {request.user.get_full_name() or request.user.username}.\n\n"
        "Regards,\nAttendance Monitoring System"
    )

    try:
        email_message = EmailMessage(
            subject=subject_line,
            body=body,
            from_email=django_settings.DEFAULT_FROM_EMAIL,
            to=[recipient_email],
        )
        filename = f"attendance_summary_by_section_{academic_year or 'ALL'}_{semester or 'ALL'}.pdf".replace(' ', '_')
        email_message.attach(filename, pdf_data, 'application/pdf')
        email_message.send(fail_silently=False)
        messages.success(request, f"Summary PDF (organized by section) sent to {recipient_email}.")
    except Exception as e:
        logger.error(f"Failed to send summary PDF: {e}")
        messages.error(request, "Failed to send summary PDF. Please check email settings.")

    return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")

# Subject Management
@login_required
def subject_list(request):
    # If user is an adviser, show the adviser features view instead
    if hasattr(request.user, 'adviser_profile') and not (request.user.is_staff or request.user.is_superuser):
        return adviser_features_view(request)
    
    search_query = request.GET.get('search', '').strip()
    instructor_filter = request.GET.get('instructor', '').strip()
    student_search = request.GET.get('student_search', '').strip()  # Search by enrolled student name
    
    # Filter subjects by user: advisers only see subjects registered to them
    subjects = filter_subjects_by_user(request.user)
    
    # Apply course-based security filtering for additional security
    subjects = filter_by_user_courses(subjects, request.user, course_field='course')
    
    # Annotate subjects with enrolled student count and prefetch related data
    subjects = subjects.prefetch_related(
        'schedules',
        'students__student'  # Prefetch enrolled students through StudentSubject
    ).annotate(
        enrolled_count=Count('students', distinct=True)
    )
    
    # Filter by subject code or name
    if search_query:
        subjects = subjects.filter(
            Q(code__icontains=search_query) |
            Q(name__icontains=search_query)
        )
    
    # Filter by instructor
    if instructor_filter:
        subjects = subjects.filter(
            Q(instructor__name__icontains=instructor_filter) |
            Q(instructor__email__icontains=instructor_filter) |
            Q(instructor__employee_id__icontains=instructor_filter)
        )
    
    # Filter by enrolled student name (find subjects where student is enrolled)
    if student_search:
        subjects = subjects.filter(
            students__student__name__icontains=student_search
        ).distinct()
    
    # Get instructors from accessible subjects for dropdown
    # For advisers, only show instructors from subjects registered to them
    accessible_subjects_for_instructors = filter_subjects_by_user(request.user)
    
    # Get unique instructors for filter dropdown (exclude None values)
    instructor_ids = accessible_subjects_for_instructors.exclude(instructor__isnull=True).values_list('instructor', flat=True).distinct()
    from .models import Instructor
    instructors = Instructor.objects.filter(id__in=instructor_ids).order_by('name')
    
    context = {
        'subjects': subjects,
        'search_query': search_query,
        'instructor_filter': instructor_filter,
        'student_search': student_search,
        'instructors': instructors,
    }
    return render(request, 'attendance/subject_list.html', context)

@login_required
def subject_add(request):
    # Determine the adviser for this subject
    adviser_obj = None
    if hasattr(request.user, 'adviser_profile'):
        adviser_obj = request.user.adviser_profile
    elif not (request.user.is_superuser or request.user.is_staff):
        messages.error(request, "You don't have permission to create subjects.")
        return redirect('subject_list')
    
    if request.method == 'POST':
        try:
            # Get form data
            code = request.POST.get('code', '').strip()
            name = request.POST.get('name', '').strip()
            instructor_input = request.POST.get('instructor', '').strip()
            schedule_days = request.POST.get('schedule_days', '').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            if not code or not name or not instructor_input:
                messages.error(request, "Code, Name, and Instructor are required fields.")
                return redirect('subject_add')
            
            # Get adviser for superusers/staff (if not already set) - must be done first
            if not adviser_obj and (request.user.is_superuser or request.user.is_staff):
                adviser_id = request.POST.get('adviser', '').strip()
                if adviser_id:
                    try:
                        adviser_obj = Adviser.objects.get(id=int(adviser_id))
                    except (Adviser.DoesNotExist, ValueError):
                        messages.error(request, "Invalid adviser selected.")
                        return redirect('subject_add')
                else:
                    messages.error(request, "Adviser is required.")
                    return redirect('subject_add')
            
            # Get or create instructor
            instructor_obj = None
            try:
                # Try to get by ID first (if it's an existing instructor)
                if adviser_obj:
                    # For advisers, filter by their adviser
                    instructor_obj = Instructor.objects.get(id=int(instructor_input), adviser=adviser_obj)
                else:
                    # For superusers/staff, search across all instructors
                    instructor_obj = Instructor.objects.get(id=int(instructor_input))
            except (ValueError, Instructor.DoesNotExist):
                # If not found by ID, try to find by name
                if adviser_obj:
                    # For advisers, search within their instructors
                    instructor_obj = Instructor.objects.filter(name__iexact=instructor_input, adviser=adviser_obj).first()
                else:
                    # For superusers/staff, search across all instructors
                    instructor_obj = Instructor.objects.filter(name__iexact=instructor_input, is_active=True).first()
                
                # If still not found, try to create new instructor
                if not instructor_obj:
                    if adviser_obj:
                        # Can create new instructor if we have an adviser
                        instructor_obj = Instructor.objects.create(
                            name=instructor_input,
                            adviser=adviser_obj
                        )
                        messages.info(request, f"Created new instructor: {instructor_obj.name}")
                    else:
                        # For superusers/staff without adviser context, cannot create new instructor
                        messages.error(request, f"Instructor '{instructor_input}' not found. Please select an existing instructor from the list, or create the instructor through an adviser account first.")
                        return redirect('subject_add')
            
            if not instructor_obj:
                messages.error(request, "Could not create or find instructor.")
                return redirect('subject_add')
            
            # Get course object (optional)
            course_obj = None
            course_id = request.POST.get('course', '').strip()
            if course_id:
                try:
                    course_obj = Course.objects.get(id=int(course_id))
                    # Security check: ensure user can assign to this course
                    accessible_courses = get_user_accessible_courses(request.user)
                    if not (request.user.is_superuser or request.user.is_staff):
                        if course_obj not in accessible_courses:
                            messages.error(request, "You don't have permission to assign subjects to this course.")
                            return redirect('subject_add')
                except (Course.DoesNotExist, ValueError):
                    messages.error(request, "Invalid course selected.")
                    return redirect('subject_add')
            
            # Get course code and course number (optional)
            course_code = request.POST.get('course_code', '').strip()
            course_number = request.POST.get('course_number', '').strip()
            semester = request.POST.get('semester', '1st Semester').strip()
            
            # Create subject with adviser
            subject = Subject.objects.create(
                code=code,
                name=name,
                instructor=instructor_obj,
                adviser=adviser_obj,  # Assign the adviser (or None)
                course=course_obj,
                course_code=course_code,
                course_number=course_number,
                semester=semester,
                schedule_days=schedule_days,
                schedule_time_start=None,  # Will be set from first schedule entry if available
                schedule_time_end=None,     # Will be set from first schedule entry if available
                is_active=is_active,
            )
            
            # Handle section assignments - REQUIRED
            section_ids = request.POST.getlist('sections')
            if not section_ids:
                messages.error(request, "At least one section is required. Please select one or more sections.")
                subject.delete()  # Delete the subject we just created
                return redirect('subject_add')
            
            try:
                sections = Section.objects.filter(id__in=section_ids, is_active=True)
                if not sections.exists():
                    messages.error(request, "No valid sections selected. Please select at least one active section.")
                    subject.delete()
                    return redirect('subject_add')
                subject.sections.set(sections)
            except Exception as e:
                messages.error(request, f"Error assigning sections: {str(e)}")
                subject.delete()
                return redirect('subject_add')
            
            # Handle weekly schedule entries (day of week and time)
            schedule_days_list = request.POST.getlist('schedule_day[]')
            schedule_time_starts = request.POST.getlist('schedule_time_start[]')
            schedule_time_ends = request.POST.getlist('schedule_time_end[]')
            
            schedule_created_count = 0
            first_schedule_start = None
            first_schedule_end = None
            
            for i, schedule_day in enumerate(schedule_days_list):
                if schedule_day and i < len(schedule_time_starts) and i < len(schedule_time_ends):
                    try:
                        day_of_week = int(schedule_day)
                        time_start_str = schedule_time_starts[i].strip()
                        time_end_str = schedule_time_ends[i].strip()
                        
                        if not time_start_str or not time_end_str:
                            continue
                        
                        # Parse time strings - handle both HH:MM and HH:MM:SS formats
                        try:
                            if len(time_start_str.split(':')) == 2:
                                time_start_obj = datetime.strptime(time_start_str, '%H:%M').time()
                            else:
                                time_start_obj = datetime.strptime(time_start_str, '%H:%M:%S').time()
                        except ValueError:
                            messages.warning(request, f"Invalid start time format: {time_start_str}. Use HH:MM format.")
                            continue
                        
                        try:
                            if len(time_end_str.split(':')) == 2:
                                time_end_obj = datetime.strptime(time_end_str, '%H:%M').time()
                            else:
                                time_end_obj = datetime.strptime(time_end_str, '%H:%M:%S').time()
                        except ValueError:
                            messages.warning(request, f"Invalid end time format: {time_end_str}. Use HH:MM format.")
                            continue
                        
                        # Validate that start time is before end time
                        if time_start_obj >= time_end_obj:
                            messages.warning(request, f"Start time ({time_start_str}) must be before end time ({time_end_str}).")
                            continue
                        
                        # Store first schedule times for fallback on Subject model
                        if first_schedule_start is None:
                            first_schedule_start = time_start_obj
                            first_schedule_end = time_end_obj
                        
                        SubjectSchedule.objects.create(
                            subject=subject,
                            day_of_week=day_of_week,
                            time_start=time_start_obj,
                            time_end=time_end_obj,
                            date=None  # Weekly schedule, not specific date
                        )
                        schedule_created_count += 1
                    except (ValueError, IndexError, TypeError) as e:
                        # Skip invalid entries but log for debugging
                        messages.warning(request, f"Skipped invalid schedule entry: {str(e)}")
                        continue
            
            # Set general schedule times on Subject model as fallback (from first schedule entry)
            if first_schedule_start and first_schedule_end:
                subject.schedule_time_start = first_schedule_start
                subject.schedule_time_end = first_schedule_end
                subject.save(update_fields=['schedule_time_start', 'schedule_time_end'])
            
            if schedule_created_count > 0:
                messages.success(request, f"Subject {subject.code} added successfully with {schedule_created_count} schedule entry/entries!")
            else:
                messages.warning(request, f"Subject {subject.code} added, but no valid schedule entries were created. Please add schedules for proper date identification.")
            
            return redirect('subject_list')
        except Exception as e:
            messages.error(request, f"Error adding subject: {str(e)}")
    
    # Get instructors for dropdown - show instructors designated to this adviser
    if request.user.is_superuser or request.user.is_staff:
        instructors = Instructor.objects.filter(is_active=True).order_by('name')
    elif hasattr(request.user, 'adviser_profile'):
        instructors = Instructor.objects.filter(adviser=request.user.adviser_profile, is_active=True).order_by('name')
    else:
        instructors = Instructor.objects.none()
    
    # Get existing values from database for dropdowns - filter by adviser or show all for admin
    if request.user.is_superuser or request.user.is_staff:
        accessible_subjects = Subject.objects.all()
    elif hasattr(request.user, 'adviser_profile'):
        accessible_subjects = Subject.objects.filter(adviser=request.user.adviser_profile)
    else:
        accessible_subjects = Subject.objects.none()
    
    codes = accessible_subjects.values_list('code', flat=True).distinct().order_by('code')
    names = accessible_subjects.values_list('name', flat=True).distinct().order_by('name')
    
    # Create a mapping of code to name for auto-fill functionality
    code_to_name = dict(accessible_subjects.values_list('code', 'name'))
    code_to_name_json = json.dumps(code_to_name)
    
    # Get accessible courses for the form
    accessible_courses = get_user_accessible_courses(request.user)
    if request.user.is_superuser or request.user.is_staff:
        all_courses = Course.objects.filter(is_active=True).order_by('code')
    else:
        all_courses = accessible_courses.order_by('code')
    
    # Get advisers for superusers/staff to select
    advisers = None
    if request.user.is_superuser or request.user.is_staff:
        advisers = Adviser.objects.all().order_by('name')
    
    # Get all active sections for selection
    sections = Section.objects.filter(is_active=True).order_by('code')
    
    return render(request, 'attendance/subject_form.html', {
        'action': 'Add',
        'instructors': instructors,
        'codes': codes,
        'names': names,
        'courses': all_courses,
        'advisers': advisers,
        'sections': sections,
        'code_to_name_json': code_to_name_json,
        'is_superuser_or_staff': request.user.is_superuser or request.user.is_staff,
    })

@login_required
def subject_edit(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    
    # Security check: ensure user can access this subject
    # Advisers can only edit subjects registered to them
    if request.user.is_superuser or request.user.is_staff:
        # Admin/staff can edit any subject
        pass
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers can only edit subjects registered to them
        if not subject.adviser or subject.adviser != request.user.adviser_profile:
            messages.error(request, "You don't have permission to edit this subject. You can only edit subjects registered to you.")
            return redirect('subject_list')
    else:
        messages.error(request, "You don't have permission to edit subjects.")
        return redirect('subject_list')
    
    # Additional course-based check
    accessible_courses = get_user_accessible_courses(request.user)
    if not (request.user.is_superuser or request.user.is_staff):
        if subject.course and subject.course not in accessible_courses:
            messages.error(request, "You don't have permission to edit this subject.")
            return redirect('subject_list')
    
    if request.method == 'POST':
        try:
            # Get form data
            code = request.POST.get('code', '').strip()
            name = request.POST.get('name', '').strip()
            instructor_input = request.POST.get('instructor', '').strip()
            schedule_days = request.POST.get('schedule_days', '').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            if not code or not name or not instructor_input:
                messages.error(request, "Code, Name, and Instructor are required fields.")
                return redirect('subject_edit', subject_id=subject_id)
            
            # Get or create instructor
            instructor_obj = None
            adviser_obj = subject.adviser
            try:
                # Try to get by ID first (if it's an existing instructor)
                instructor_obj = Instructor.objects.get(id=int(instructor_input), adviser=adviser_obj)
            except (ValueError, Instructor.DoesNotExist):
                # If not found by ID, try to find by name for this adviser
                instructor_obj = Instructor.objects.filter(name__iexact=instructor_input, adviser=adviser_obj).first()
                
                # If still not found, create new instructor
                if not instructor_obj:
                    instructor_obj = Instructor.objects.create(
                        name=instructor_input,
                        adviser=adviser_obj
                    )
                    messages.info(request, f"Created new instructor: {instructor_obj.name}")
            
            if not instructor_obj:
                messages.error(request, "Could not create or find instructor.")
                return redirect('subject_edit', subject_id=subject_id)
            
            # Get course object (optional)
            course_obj = None
            course_id = request.POST.get('course', '').strip()
            if course_id:
                try:
                    course_obj = Course.objects.get(id=int(course_id))
                    # Security check: ensure user can assign to this course
                    if not (request.user.is_superuser or request.user.is_staff):
                        if course_obj not in accessible_courses:
                            messages.error(request, "You don't have permission to assign subjects to this course.")
                            return redirect('subject_edit', subject_id=subject_id)
                except (Course.DoesNotExist, ValueError):
                    messages.error(request, "Invalid course selected.")
                    return redirect('subject_edit', subject_id=subject_id)
            
            # Get course code and course number (optional)
            course_code = request.POST.get('course_code', '').strip()
            course_number = request.POST.get('course_number', '').strip()
            semester = request.POST.get('semester', '1st Semester').strip()
            
            # Update subject basic info
            subject.code = code
            subject.name = name
            subject.instructor = instructor_obj
            subject.course = course_obj
            subject.course_code = course_code
            subject.course_number = course_number
            subject.semester = semester
            subject.schedule_days = schedule_days
            subject.is_active = is_active
            
            # Handle section assignments - REQUIRED
            section_ids = request.POST.getlist('sections')
            if not section_ids:
                messages.error(request, "At least one section is required. Please select one or more sections.")
                return redirect('subject_edit', subject_id=subject_id)
            
            try:
                sections = Section.objects.filter(id__in=section_ids, is_active=True)
                if not sections.exists():
                    messages.error(request, "No valid sections selected. Please select at least one active section.")
                    return redirect('subject_edit', subject_id=subject_id)
                subject.sections.set(sections)
            except Exception as e:
                messages.error(request, f"Error assigning sections: {str(e)}")
                return redirect('subject_edit', subject_id=subject_id)
            
            # Delete existing schedule entries and create new ones
            SubjectSchedule.objects.filter(subject=subject).delete()
            
            # Handle weekly schedule entries (day of week and time)
            schedule_days_list = request.POST.getlist('schedule_day[]')
            schedule_time_starts = request.POST.getlist('schedule_time_start[]')
            schedule_time_ends = request.POST.getlist('schedule_time_end[]')
            
            schedule_created_count = 0
            first_schedule_start = None
            first_schedule_end = None
            
            for i, schedule_day in enumerate(schedule_days_list):
                if schedule_day and i < len(schedule_time_starts) and i < len(schedule_time_ends):
                    try:
                        day_of_week = int(schedule_day)
                        time_start_str = schedule_time_starts[i].strip()
                        time_end_str = schedule_time_ends[i].strip()
                        
                        if not time_start_str or not time_end_str:
                            continue
                        
                        # Parse time strings - handle both HH:MM and HH:MM:SS formats
                        try:
                            if len(time_start_str.split(':')) == 2:
                                time_start_obj = datetime.strptime(time_start_str, '%H:%M').time()
                            else:
                                time_start_obj = datetime.strptime(time_start_str, '%H:%M:%S').time()
                        except ValueError:
                            messages.warning(request, f"Invalid start time format: {time_start_str}. Use HH:MM format.")
                            continue
                        
                        try:
                            if len(time_end_str.split(':')) == 2:
                                time_end_obj = datetime.strptime(time_end_str, '%H:%M').time()
                            else:
                                time_end_obj = datetime.strptime(time_end_str, '%H:%M:%S').time()
                        except ValueError:
                            messages.warning(request, f"Invalid end time format: {time_end_str}. Use HH:MM format.")
                            continue
                        
                        # Validate that start time is before end time
                        if time_start_obj >= time_end_obj:
                            messages.warning(request, f"Start time ({time_start_str}) must be before end time ({time_end_str}).")
                            continue
                        
                        # Store first schedule times for fallback on Subject model
                        if first_schedule_start is None:
                            first_schedule_start = time_start_obj
                            first_schedule_end = time_end_obj
                        
                        SubjectSchedule.objects.create(
                            subject=subject,
                            day_of_week=day_of_week,
                            time_start=time_start_obj,
                            time_end=time_end_obj,
                            date=None  # Weekly schedule, not specific date
                        )
                        schedule_created_count += 1
                    except (ValueError, IndexError, TypeError) as e:
                        # Skip invalid entries but log for debugging
                        messages.warning(request, f"Skipped invalid schedule entry: {str(e)}")
                        continue
            
            # Set general schedule times on Subject model as fallback (from first schedule entry)
            if first_schedule_start and first_schedule_end:
                subject.schedule_time_start = first_schedule_start
                subject.schedule_time_end = first_schedule_end
            else:
                # If no schedules, clear the fallback times
                subject.schedule_time_start = None
                subject.schedule_time_end = None
            
            subject.save()
            
            if schedule_created_count > 0:
                messages.success(request, f"Subject {subject.code} updated successfully with {schedule_created_count} schedule entry/entries!")
            else:
                messages.warning(request, f"Subject {subject.code} updated, but no valid schedule entries were created. Please add schedules for proper date identification.")
            
            return redirect('subject_list')
        except Exception as e:
            messages.error(request, f"Error updating subject: {str(e)}")
    
    # Get instructors for dropdown - show instructors designated to this adviser
    if request.user.is_superuser or request.user.is_staff:
        instructors = Instructor.objects.filter(is_active=True).order_by('name')
    elif hasattr(request.user, 'adviser_profile'):
        instructors = Instructor.objects.filter(adviser=request.user.adviser_profile, is_active=True).order_by('name')
    else:
        instructors = Instructor.objects.none()
    
    # Get existing values for code/name dropdowns
    if request.user.is_superuser or request.user.is_staff:
        accessible_subjects = Subject.objects.all()
    elif hasattr(request.user, 'adviser_profile'):
        accessible_subjects = Subject.objects.filter(adviser=request.user.adviser_profile)
    else:
        accessible_subjects = Subject.objects.none()
    
    codes = accessible_subjects.values_list('code', flat=True).distinct().order_by('code')
    names = accessible_subjects.values_list('name', flat=True).distinct().order_by('name')
    
    # Create a mapping of code to name for auto-fill functionality
    code_to_name = dict(accessible_subjects.values_list('code', 'name'))
    code_to_name_json = json.dumps(code_to_name)
    
    # Get accessible courses for the form
    accessible_courses = get_user_accessible_courses(request.user)
    if request.user.is_superuser or request.user.is_staff:
        all_courses = Course.objects.filter(is_active=True).order_by('code')
    else:
        all_courses = accessible_courses.order_by('code')
    
    # Get all active sections for selection
    sections = Section.objects.filter(is_active=True).order_by('code')
    
    return render(request, 'attendance/subject_form.html', {
        'subject': subject,
        'action': 'Edit',
        'instructors': instructors,
        'codes': codes,
        'names': names,
        'courses': all_courses,
        'sections': sections,
        'code_to_name_json': code_to_name_json,
    })

@login_required
def subject_delete(request, subject_id):
    if request.method == 'POST':
        subject = get_object_or_404(Subject, id=subject_id)
        
        # Security check: ensure user can delete this subject
        # Advisers can only delete their own subjects, admin can delete all
        if request.user.is_superuser or request.user.is_staff:
            # Admin/staff can delete any subject
            pass
        elif hasattr(request.user, 'adviser_profile'):
            # Advisers can only delete subjects registered to them
            if not subject.adviser or subject.adviser != request.user.adviser_profile:
                messages.error(request, "You don't have permission to delete this subject. You can only delete subjects registered to you.")
                return redirect('subject_list')
        else:
            messages.error(request, "You don't have permission to delete subjects.")
            return redirect('subject_list')
        
        subject_code = subject.code
        subject.delete()
        messages.success(request, f"Subject {subject_code} deleted successfully!")
    return redirect('subject_list')

@login_required
def assign_students_to_subject(request, subject_id):
    subject = get_object_or_404(Subject, id=subject_id)
    
    # Security check: ensure user can access this subject
    # Advisers can only assign students to their own subjects, admin can assign to all
    if request.user.is_superuser or request.user.is_staff:
        # Admin/staff can assign to any subject
        pass
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers can only assign to subjects registered to them
        if not subject.adviser or subject.adviser != request.user.adviser_profile:
            messages.error(request, "You don't have permission to assign students to this subject. You can only assign students to subjects registered to you.")
            return redirect('subject_list')
    else:
        messages.error(request, "You don't have permission to assign students to subjects.")
        return redirect('subject_list')
    
    # Additional course-based check
    accessible_courses = get_user_accessible_courses(request.user)
    if not (request.user.is_superuser or request.user.is_staff):
        if subject.course and subject.course not in accessible_courses:
            messages.error(request, "You don't have permission to assign students to this subject.")
            return redirect('subject_list')
    
    if request.method == 'POST':
        student_ids = request.POST.getlist('student_ids')
        academic_year = request.POST.get('academic_year', '2025-2026')
        semester = request.POST.get('semester', '1st Semester')
        
        for student_id in student_ids:
            try:
                student = Student.objects.get(id=student_id)
                # Security check: ensure student is in accessible course
                if not (request.user.is_superuser or request.user.is_staff):
                    if student.course not in accessible_courses:
                        messages.warning(request, f"Skipped {student.name}: Not in your accessible courses.")
                        continue
                StudentSubject.objects.get_or_create(
                    student=student,
                    subject=subject,
                    academic_year=academic_year,
                    semester=semester,
                )
            except Exception as e:
                messages.error(request, f"Error assigning student: {str(e)}")
        
        messages.success(request, f"Students assigned to {subject.code} successfully!")
        return redirect('subject_list')
    
    enrolled_students = StudentSubject.objects.filter(subject=subject).values_list('student_id', flat=True)
    all_students = Student.objects.exclude(id__in=enrolled_students)
    
    # Filter students by accessible courses
    all_students = filter_by_user_courses(all_students, request.user)
    
    # Filter students by subject's assigned sections - strict matching required
    subject_sections = subject.sections.all()
    if subject_sections.exists():
        # Only show students from the assigned sections
        all_students = all_students.filter(section__in=subject_sections)
    else:
        # If subject has no sections assigned, show no students (sections are required)
        all_students = Student.objects.none()
    
    context = {
        'subject': subject,
        'students': all_students,
        'enrolled_students': Student.objects.filter(id__in=enrolled_students),
    }
    return render(request, 'attendance/assign_students.html', context)

# RFID Attendance Scan
def validate_timeout_time(subject, attendance_date, scan_time, schedule=None, settings=None):
    """
    Validate if time-out is allowed at the given time.
    Time-out is only allowed 15 minutes before the class ends.
    
    Returns a tuple: (is_valid: bool, error_message: str)
    """
    if settings is None:
        settings = get_cached_settings()
    
    # Get class end time
    class_end = None
    
    # First try to get from schedule
    if schedule:
        class_end = schedule.time_end
    elif subject.schedule_time_end:
        class_end = subject.schedule_time_end
    else:
        class_end = settings.class_end_time
    
    if not class_end:
        # If no end time is set, allow time-out
        return True, None
    
    # Convert to datetime for comparison
    scan_datetime = make_aware_datetime(attendance_date, scan_time)
    end_datetime = make_aware_datetime(attendance_date, class_end)
    
    # Calculate earliest timeout using configured minutes
    timeout_minutes = getattr(settings, 'timeout_before_minutes', 15)
    earliest_timeout = end_datetime - timedelta(minutes=timeout_minutes)
    
    # Check if scan time is at least the configured minutes before class ends
    if scan_datetime < earliest_timeout:
        earliest_timeout_str = earliest_timeout.time().strftime('%I:%M %p')
        class_end_str = class_end.strftime('%I:%M %p')
        return False, f"Time-out is only allowed {timeout_minutes} minutes before class ends. Earliest time-out: {earliest_timeout_str} (Class ends at {class_end_str})"
    
    return True, None

def check_and_send_warning_email(student, subject):
    """
    Check if student has reached the warning threshold for absences and send warning email if needed.
    
    Args:
        student: Student model instance
        subject: Subject model instance
    """
    settings = get_cached_settings()
    
    # Check if email notifications are enabled
    if not settings.email_notifications_enabled:
        return
    
    # Check if student has an email
    if not student.email:
        return
    
    # Get student's enrollment for this subject (get the most recent one)
    student_subject = StudentSubject.objects.filter(
        student=student,
        subject=subject
    ).order_by('-enrolled_at').first()
    
    if not student_subject:
        return
    
    # Count total absences for this subject (all time, or could be filtered by academic year/semester)
    absences = Attendance.objects.filter(
        student=student,
        subject=subject,
        status='ABSENT'
    ).count()
    
    # Check if absences have reached the warning threshold
    if absences >= settings.send_warnings_after:
        # Check if we've already sent a warning for this threshold (avoid spam)
        # Look for recent warning emails (within last 7 days) for this student and subject
        from datetime import timedelta
        recent_warnings = EmailLog.objects.filter(
            student=student,
            email_type='WARNING',
            status='SENT',
            sent_at__gte=timezone.now() - timedelta(days=7)
        ).exists()
        
        # Only send if we haven't sent a warning recently
        if not recent_warnings:
            try:
                # Generate warning message
                warning_message = f"""Dear {student.name},

This is an automated warning regarding your attendance in {subject.code} - {subject.name}.

You have accumulated {absences} absence(s), which has reached or exceeded the warning threshold of {settings.send_warnings_after} absence(s).

Please be advised that continued absences may affect your academic standing. We encourage you to:
- Attend all scheduled classes
- Contact your instructor if you have valid reasons for absences
- Review the attendance policy in your course syllabus

Current Absences: {absences}
Warning Threshold: {settings.send_warnings_after}

If you have any questions or concerns, please contact your instructor or academic adviser.

Best regards,
Attendance Monitoring System
University Attendance Office"""
                
                # Send warning email
                send_attendance_email(
                    student=student,
                    email_to=student.email,
                    subject=f"Attendance Warning - {subject.code}",
                    message_body=warning_message,
                    email_type='WARNING',
                    check_duplicate=True,
                    duplicate_window_hours=24,  # Prevent duplicate warnings within 24 hours
                    silent=False
                )
            except Exception as e:
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Failed to send warning email to {student.email}: {str(e)}")

def send_attendance_confirmation_email(student, subject, attendance_date, time_in=None, time_out=None, status='PRESENT'):
    """
    Send an email notification to the student when attendance is recorded.
    
    Args:
        student: Student model instance
        subject: Subject model instance
        attendance_date: Date of attendance
        time_in: Time in (TimeField or None)
        time_out: Time out (TimeField or None)
        status: Attendance status (PRESENT, LATE, etc.)
    """
    # Check if email notifications are enabled
    settings = get_cached_settings()
    if not settings.email_notifications_enabled:
        return
    
    # Check if student has an email
    if not student.email:
        return
    
    try:
        # Determine email type and content
        if time_out:
            # Check-out notification
            email_type = 'CUSTOM'
            subject_line = f"Attendance Check-Out Confirmation - {subject.code}"
            time_in_str = time_in.strftime('%I:%M %p') if time_in else 'N/A'
            time_out_str = time_out.strftime('%I:%M %p')
            
            message_body = f"""Dear {student.name},

Your attendance has been recorded for {subject.code} - {subject.name}.

Date: {attendance_date.strftime('%B %d, %Y')}
Time In: {time_in_str}
Time Out: {time_out_str}
Status: {status}

Thank you for your attendance.

Best regards,
Attendance System"""
        else:
            # Check-in notification
            email_type = 'CUSTOM'
            subject_line = f"Attendance Check-In Confirmation - {subject.code}"
            time_in_str = time_in.strftime('%I:%M %p') if time_in else 'N/A'
            
            message_body = f"""Dear {student.name},

Your attendance has been recorded for {subject.code} - {subject.name}.

Date: {attendance_date.strftime('%B %d, %Y')}
Time In: {time_in_str}
Status: {status}

Thank you for your attendance.

Best regards,
Attendance System"""
        
        # Send email (use duplicate_window_hours=1 to prevent duplicate emails within 1 hour)
        send_attendance_email(
            student=student,
            email_to=student.email,
            subject=subject_line,
            message_body=message_body,
            email_type=email_type,
            check_duplicate=True,
            duplicate_window_hours=1,  # Prevent duplicate emails within 1 hour
            silent=False
        )
    except Exception as e:
        # Log error but don't interrupt the attendance recording process
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Failed to send attendance confirmation email to {student.email}: {str(e)}")

@login_required
@never_cache  # Prevent browser caching to ensure session state is always current
def scan_view(request):
    # Filter subjects: If admin, show ALL subjects; otherwise filter by adviser's instructors only
    if request.user.is_superuser or request.user.is_staff:
        subjects_qs = Subject.objects.filter(is_active=True).prefetch_related('schedules')
    else:
        # For advisers: show ONLY subjects taught by their assigned instructors
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            subjects_qs = Subject.objects.filter(
                is_active=True,
                instructor__adviser=adviser
            ).prefetch_related('schedules')
        else:
            subjects_qs = Subject.objects.none()

    # Cache settings and current Manila time for auto subject selection
    settings = get_cached_settings()
    now_manila = get_manila_now()
    today = now_manila.date()
    current_time = now_manila.time()

    # Identify a subject whose schedule is active right now using strict window (no grace)
    auto_subject = None
    auto_subject_window_start = None
    for subj in subjects_qs:
        try:
            strict_schedule = get_exact_active_schedule(subj, today, current_time, settings)
        except Exception:
            continue

        if not strict_schedule:
            continue

        # Pick the earliest starting active class strictly
        window_start_dt = make_aware_datetime(today, strict_schedule.time_start)
        if auto_subject_window_start is None or window_start_dt < auto_subject_window_start:
            auto_subject = subj
            auto_subject_window_start = window_start_dt
    
    # Auto-switch to the subject whose schedule is currently active
    # BUT: Allow admins to manually select subjects
    auto_selected = False
    active_subject = None
    is_admin = request.user.is_superuser or request.user.is_staff
    
    # Check if admin has manually selected a subject via URL parameter
    active_subject_id = request.GET.get('subject_id')
    manual_subject = None
    if active_subject_id:
        try:
            manual_subject = subjects_qs.filter(id=active_subject_id).first()
        except (ValueError, TypeError):
            pass
    
    if is_admin and manual_subject:
        # Admin has manually selected a subject - use it
        active_subject = manual_subject
        auto_selected = False
    elif auto_subject:
        # Use the subject with active schedule (for non-admins or when admin hasn't selected)
        active_subject = auto_subject
        auto_selected = True
    elif manual_subject:
        # Fallback to manually selected subject
        active_subject = manual_subject
    else:
        # Use first active subject as last resort
        active_subject = subjects_qs.first()
    
    # Always display all active subjects for the adviser in the dropdown
    # This allows easy switching between subjects
    subjects_to_display = subjects_qs
    
    # Filter last_scan based on active subject if one is selected
    if active_subject:
        # Show last scan for the active subject
        last_scan = Attendance.objects.select_related('student', 'subject').filter(
            subject=active_subject
        ).order_by('-created_at').first()
    else:
        # If no active subject, show last scan from any accessible subject
        accessible_subject_ids = subjects_qs.values_list('id', flat=True)
        last_scan = Attendance.objects.select_related('student', 'subject').filter(
            subject_id__in=accessible_subject_ids
        ).order_by('-created_at').first()
    
    # Handle POST requests first before creating context
    if request.method == 'POST' and request.POST.get('toggle_photo'):
        # Handle toggle photo action separately and return immediately
        current = request.session.get('show_student_photo', True)
        request.session['show_student_photo'] = not current
        request.session.modified = True  # Explicitly mark session as modified
        request.session.save()  # Force save to ensure it persists
        return redirect(request.get_full_path())
    
    # Handle toggle timeout display action
    if request.method == 'POST' and request.POST.get('toggle_timeout'):
        # Only allow admins to toggle this setting
        if is_admin:
            settings = SystemSettings.get_settings()
            settings.enable_timeout_display = not settings.enable_timeout_display
            settings.save()
            messages.success(request, f'TIME OUT display has been {"enabled" if settings.enable_timeout_display else "disabled"}.')
        else:
            messages.error(request, 'Only administrators can change this setting.')
        return redirect(request.get_full_path())
    
    # Get last scanned student from session for modal display
    # Note: Use pop() to remove it after displaying once
    last_scanned_student = request.session.pop('last_scanned_student', None)
    
    # Get photo display preference from session (default to True)
    show_photo = request.session.get('show_student_photo', True)
    
    # Get system settings for timeout display
    settings = SystemSettings.get_settings()
    enable_timeout_display = settings.enable_timeout_display
    
    context = {
        'subject': active_subject,
        'subjects': subjects_to_display,
        'last_scan': last_scan,
        'last_scanned_student': last_scanned_student,
        'auto_selected_subject_id': active_subject.id if (auto_selected and active_subject) else None,
        'show_photo': show_photo,
        'is_admin': is_admin,
        'auto_selected': auto_selected,
        'enable_timeout_display': enable_timeout_display,
    }
    
    if request.method == 'POST':
            
            rfid_id = request.POST.get('rfid_id', '').strip()
            subject_id = request.POST.get('subject_id', '')
            manual_time = request.POST.get('manual_time', '')
            
            # Validate and get subject from POST - this takes priority over GET
            final_subject = None
            if subject_id:
                try:
                    post_subject = subjects_qs.filter(id=subject_id).first()
                    if post_subject:
                        final_subject = post_subject
                        active_subject = post_subject
                        context['subject'] = active_subject
                    else:
                        # If POST subject_id is invalid, try to use GET or default
                        if active_subject:
                            final_subject = active_subject
                        else:
                            final_subject = subjects_qs.first()
                            active_subject = final_subject
                            context['subject'] = active_subject
                except (ValueError, TypeError) as e:
                    messages.error(request, f"Invalid subject ID: {str(e)}")
            elif active_subject:
                final_subject = active_subject
            else:
                # No subject_id in POST and no active_subject, get default
                final_subject = subjects_qs.first()
                active_subject = final_subject
                context['subject'] = active_subject
            
            if not rfid_id:
                messages.error(request, "Please scan an RFID card.")
            elif not final_subject:
                messages.error(request, "Please select an active subject.")
            else:
                try:
                    # Optimized query: use only() to fetch only needed fields for faster lookup
                    # Also select_related for profile_picture to avoid additional queries
                    student = Student.objects.only('id', 'name', 'rfid_id', 'email', 'profile_picture').select_related(None).get(rfid_id=rfid_id)
                    subject = final_subject
                    
                    # Check if student is enrolled in this subject (any semester/year)
                    # Optimized: use exists() for faster check
                    enrollment = StudentSubject.objects.filter(
                        student=student,
                        subject=subject
                    ).exists()
                    
                    if not enrollment:
                        # Get list of subjects student is enrolled in for better error message
                        student_subjects = StudentSubject.objects.filter(
                            student=student
                        ).select_related('subject').only('subject__code', 'subject__name').values_list('subject__code', 'subject__name')
                        
                        enrolled_list = ', '.join([f"{code} - {name}" for code, name in student_subjects]) if student_subjects else 'None'
                        
                        error_msg = (
                            f"✗ Enrollment Error: {student.name} (RFID: {rfid_id}) is not enrolled in {subject.code} - {subject.name}. "
                            f"Student's enrolled subjects: {enrolled_list if enrolled_list != 'None' else 'None (no enrollments found)'}"
                        )
                        
                        messages.error(request, error_msg)
                        return redirect(reverse('scan'))
                    
                    # Get current time in Manila timezone
                    now_manila = get_manila_now()
                    today = now_manila.date()
                    # Use cached settings for better performance
                    settings = get_cached_settings()
                    
                    # Determine scan time (use manual time if provided, otherwise current time in Manila)
                    # Use actual current time with seconds for accurate validation
                    now_time = now_manila.time()
                    scan_time = now_time  # Keep actual time for validation
                    attendance_date = today
                    
                    if manual_time:
                        try:
                            # Parse time - try HH:MM format first
                            parsed_time = datetime.strptime(manual_time, '%H:%M').time()
                            scan_time = parsed_time
                            # If manual time is provided, we still use today's date
                        except ValueError:
                            # Try with seconds format
                            try:
                                parsed_time = datetime.strptime(manual_time, '%H:%M:%S').time()
                                scan_time = parsed_time
                            except:
                                # If parsing fails, use current time
                                scan_time = now_time
                    
                    # Determine schedule active at this time WITH grace periods (early + late attendance)
                    schedule = get_active_schedule_with_grace(subject, attendance_date, scan_time, settings)

                    # Enforce schedule requirement: disallow scans if no active schedule (including grace periods)
                    if not schedule:
                        day_of_week = attendance_date.weekday()
                        day_name = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'][day_of_week]
                        
                        # Get all schedules for this day to show in error message
                        schedules_for_day = SubjectSchedule.objects.filter(
                            subject=subject,
                            day_of_week=day_of_week,
                            date__isnull=True
                        ).order_by('time_start')
                        
                        if schedules_for_day.exists():
                            schedule_info = []
                            for sched in schedules_for_day:
                                start_dt = make_aware_datetime(attendance_date, sched.time_start)
                                end_dt = make_aware_datetime(attendance_date, sched.time_end)
                                early_start = (start_dt - timedelta(minutes=settings.early_attendance_minutes)).time()
                                late_end = (end_dt + timedelta(minutes=settings.late_attendance_minutes)).time()
                                schedule_info.append(
                                    f"{sched.time_start.strftime('%I:%M %p')} - {sched.time_end.strftime('%I:%M %p')} "
                                    f"(Allowed: {early_start.strftime('%I:%M %p')} - {late_end.strftime('%I:%M %p')})"
                                )
                            schedule_str = " | ".join(schedule_info)
                            messages.error(
                                request, 
                                f"✗ Attendance not allowed. {subject.code} has no active schedule at {scan_time.strftime('%I:%M %p')} on {day_name}. "
                                f"Valid time windows: {schedule_str}"
                            )
                        else:
                            messages.error(request, f"✗ Attendance not allowed. {subject.code} has no schedule configured for {day_name}.")
                        return redirect(reverse('scan'))

                    # Check if student already has both time_in and time_out recorded for this exact schedule today
                    existing_attendance_check = Attendance.objects.filter(
                        student=student,
                        subject=subject,
                        date=attendance_date,
                        schedule=schedule
                    ).first()
                    
                    if existing_attendance_check and existing_attendance_check.time_in and existing_attendance_check.time_out:
                        # Student already has both time_in and time_out
                        time_in_str = existing_attendance_check.time_in.strftime('%I:%M %p')
                        time_out_str = existing_attendance_check.time_out.strftime('%I:%M %p')
                        messages.info(request, f"ℹ You already have time in and time out recorded for today. Time In: {time_in_str}, Time Out: {time_out_str}")
                        return redirect(reverse('scan'))
                    
                    # Strict validation already performed above (schedule required)
                    
                    # Normalize time only when storing to database (remove seconds/microseconds)
                    stored_time = scan_time.replace(second=0, microsecond=0)
                    
                    # Use transaction with locking to prevent duplicate records
                    with transaction.atomic():
                        # Get or create attendance record per student/subject/date and schedule slot
                        # Use select_for_update to lock the row and prevent race conditions
                        get_or_create_kwargs = {
                            'student': student,
                            'subject': subject,
                            'date': attendance_date,
                        }
                        if schedule:
                            get_or_create_kwargs['schedule'] = schedule
                        else:
                            get_or_create_kwargs['schedule'] = None

                        existing_attendance, created = Attendance.objects.select_for_update().get_or_create(
                            **get_or_create_kwargs,
                            defaults={
                                'time': stored_time,  # Actual scan time
                                'time_in': stored_time,  # Actual scan time for check-in
                                'time_out': None,  # Initially no time-out
                                'status': 'PRESENT'
                            }
                        )
                        
                        # Determine status based on time (if this is a new record, we'll update it)
                        # Determine status relative to schedule start time only
                        class_start = schedule.time_start
                        
                        status = 'PRESENT'
                        if class_start:
                            scan_datetime = make_aware_datetime(attendance_date, scan_time)
                            start_datetime = make_aware_datetime(attendance_date, class_start)
                            
                            # Calculate time difference in minutes
                            time_diff = scan_datetime - start_datetime
                            minutes_late = time_diff.total_seconds() / 60
                            
                            # Enhanced late determination using both grace_period and late_threshold settings
                            # - Within grace_period_minutes: PRESENT
                            # - Between grace_period and late_threshold_minutes: LATE
                            # - Beyond late_threshold_minutes: ABSENT (too late)
                            if minutes_late > settings.late_threshold_minutes:
                                status = 'ABSENT'  # Too late, marked as absent
                            elif minutes_late > settings.grace_period_minutes:
                                status = 'LATE'  # Late but within acceptable threshold
                            else:
                                status = 'PRESENT'  # On time or within grace period
                        
                        # Pre-calculate timeout validity once
                        is_timeout_valid, timeout_error = validate_timeout_time(
                            subject, attendance_date, scan_time, schedule, settings
                        )

                        # Check if this should be a time-out or a combined one-tap time-out update
                        should_do_timeout = False

                        # Case 1: Existing record with time_in, no time_out yet -> normal time-out
                        if not created and existing_attendance.time_out is None and existing_attendance.time_in is not None:
                            if is_timeout_valid:
                                should_do_timeout = True

                        # Case 2: One-tap time-out has been DISABLED
                        # Students must explicitly scan again to time-out
                        # Do NOT automatically create time-out on first scan
                        one_tap_timeout = False
                        
                        if should_do_timeout or one_tap_timeout:
                            # Valid time-out - student is checking out
                            # Use actual scan time for time_out (not scheduled time)
                            time_out_to_set = stored_time

                            # Only update if time_out is not already set or if new time is different
                            if existing_attendance.time_out is None or existing_attendance.time_out != time_out_to_set:
                                # For one-tap timeout, ensure time_in is set (defaults already set on created)
                                if existing_attendance.time_in is None:
                                    existing_attendance.time_in = stored_time
                                existing_attendance.time_out = time_out_to_set
                                
                                # Recalculate status based on time_in (not current scan time)
                                # If student has both time_in and time_out, they attended the class
                                timeout_status = 'PRESENT'
                                if class_start and existing_attendance.time_in:
                                    timein_datetime = make_aware_datetime(attendance_date, existing_attendance.time_in)
                                    start_datetime = make_aware_datetime(attendance_date, class_start)
                                    time_diff = timein_datetime - start_datetime
                                    minutes_late = time_diff.total_seconds() / 60
                                    
                                    # Student attended (has both time_in and time_out)
                                    # They should be PRESENT or LATE, never ABSENT
                                    if minutes_late > settings.late_threshold_minutes:
                                        timeout_status = 'LATE'  # Very late but attended
                                    elif minutes_late > settings.grace_period_minutes:
                                        timeout_status = 'LATE'  # Late but within threshold
                                    else:
                                        timeout_status = 'PRESENT'  # On time
                                
                                existing_attendance.status = timeout_status
                                existing_attendance.save(update_fields=['time_in', 'time_out', 'status'])
                                time_in_str = existing_attendance.time_in.strftime('%I:%M %p') if existing_attendance.time_in else 'N/A'
                                time_out_str = existing_attendance.time_out.strftime('%I:%M %p')
                                messages.success(request, f"✓ Time Out recorded! {student.name} - Time In: {time_in_str}, Time Out: {time_out_str}")

                                # Get profile picture URL efficiently (cached inline to avoid method call overhead)
                                profile_picture_url = student.profile_picture.url if student.profile_picture else None

                                # Store student info in session for display modal
                                request.session['last_scanned_student'] = {
                                    'id': student.id,
                                    'name': student.name,
                                    'rfid_id': student.rfid_id,
                                    'profile_picture_url': profile_picture_url,
                                    'action': 'time_out',
                                    'time_in': time_in_str,
                                    'time_out': time_out_str,
                                    'status': existing_attendance.status,
                                    'subject_code': subject.code
                                }

                                # After committing DB changes, send email and forward payload without blocking
                                def _post_commit_timeout_actions(att_id, student_id):
                                    try:
                                        att = Attendance.objects.select_related('student', 'subject').get(id=att_id)
                                        # Send email notification for check-out (async)
                                        run_async(
                                            send_attendance_confirmation_email,
                                            student=att.student,
                                            subject=att.subject,
                                            attendance_date=att.date,
                                            time_in=att.time_in,
                                            time_out=att.time_out,
                                            status=att.status,
                                        )
                                        # Forward attendance to configured remote hosts asynchronously
                                        try:
                                            payload = {
                                                'student_rfid': att.student.rfid_id,
                                                'student_id': getattr(att.student, 'student_id', None),
                                                'student_name': att.student.name,
                                                'subject_code': att.subject.code if att.subject else None,
                                                'date': att.date.strftime('%Y-%m-%d'),
                                                'time_in': att.time_in.strftime('%H:%M') if att.time_in else None,
                                                'time_out': att.time_out.strftime('%H:%M') if att.time_out else None,
                                                'status': att.status,
                                                'action': 'time_out'
                                            }
                                            send_attendance_to_hosts_async(payload)
                                        except Exception:
                                            logger.exception('Failed to enqueue attendance forward for time_out')
                                    except Exception:
                                        logger.exception('Post-commit timeout actions failed')

                                try:
                                    transaction.on_commit(lambda att_id=existing_attendance.id, sid=student.id: _post_commit_timeout_actions(att_id, sid))
                                except Exception:
                                    logger.exception('Failed to register post-commit timeout actions')
                            else:
                                # Time-out already recorded at this time - no duplicate
                                time_in_str = existing_attendance.time_in.strftime('%I:%M %p') if existing_attendance.time_in else 'N/A'
                                time_out_str = existing_attendance.time_out.strftime('%I:%M %p') if existing_attendance.time_out else 'N/A'
                                messages.info(request, f"ℹ Time-out already recorded at {time_out_str}. No duplicate created.")
                        else:
                            # Student is checking in (time in) or updating existing record
                            if existing_attendance.time_in is not None:
                                # Preserve original time-in to avoid accidental changes from re-scans
                                time_in_str = existing_attendance.time_in.strftime('%I:%M %p') if existing_attendance.time_in else 'N/A'
                                time_out_str = existing_attendance.time_out.strftime('%I:%M %p') if existing_attendance.time_out else 'N/A'
                                messages.info(
                                    request,
                                    f"ℹ Time-in already recorded at {time_in_str}. "
                                    f"{'Time-out recorded at ' + time_out_str if existing_attendance.time_out else 'Time-out not yet recorded.'}"
                                )
                            else:
                                # Only set time-in when it has not been recorded yet
                                # Use actual scan time for time_in
                                existing_attendance.time = stored_time  # Keep for backward compatibility
                                existing_attendance.time_in = stored_time  # Record actual scan time
                                existing_attendance.status = status
                                existing_attendance.save(update_fields=['time', 'time_in', 'status'])
                                time_in_str = stored_time.strftime('%I:%M %p')
                                messages.success(request, f"✓ Time In recorded! {student.name} - {status} at {time_in_str}")

                                # Get profile picture URL efficiently (cached inline to avoid method call overhead)
                                profile_picture_url = student.profile_picture.url if student.profile_picture else None

                                # Store student info in session for display modal
                                request.session['last_scanned_student'] = {
                                    'id': student.id,
                                    'name': student.name,
                                    'rfid_id': student.rfid_id,
                                    'profile_picture_url': profile_picture_url,
                                    'action': 'time_in',
                                    'time_in': time_in_str,
                                    'time_out': None,
                                    'status': status,
                                    'subject_code': subject.code
                                }

                                # After committing DB changes, send email and forward payload without blocking
                                def _post_commit_timein_actions(att_id):
                                    try:
                                        att = Attendance.objects.select_related('student', 'subject').get(id=att_id)
                                        # Send email notification for check-in (async)
                                        run_async(
                                            send_attendance_confirmation_email,
                                            student=att.student,
                                            subject=att.subject,
                                            attendance_date=att.date,
                                            time_in=att.time_in,
                                            time_out=None,
                                            status=att.status,
                                        )
                                        # Forward attendance to configured remote hosts asynchronously
                                        try:
                                            payload = {
                                                'student_rfid': att.student.rfid_id,
                                                'student_id': getattr(att.student, 'student_id', None),
                                                'student_name': att.student.name,
                                                'subject_code': att.subject.code if att.subject else None,
                                                'date': att.date.strftime('%Y-%m-%d'),
                                                'time_in': att.time_in.strftime('%H:%M') if att.time_in else None,
                                                'time_out': None,
                                                'status': att.status,
                                                'action': 'time_in'
                                            }
                                            send_attendance_to_hosts_async(payload)
                                        except Exception:
                                            logger.exception('Failed to enqueue attendance forward for time_in')
                                    except Exception:
                                        logger.exception('Post-commit time-in actions failed')

                                try:
                                    transaction.on_commit(lambda att_id=existing_attendance.id: _post_commit_timein_actions(att_id))
                                except Exception:
                                    logger.exception('Failed to register post-commit time-in actions')

                                # Check and send warning email if student has reached absence threshold
                                if status == 'ABSENT':
                                    try:
                                        transaction.on_commit(lambda s=student, sub=subject: run_async(check_and_send_warning_email, s, sub))
                                    except Exception:
                                        logger.exception('Failed to register post-commit warning email action')
                            
                        return redirect(reverse('scan'))

                        
                except Student.DoesNotExist:
                    messages.error(request, "✗ RFID card not recognized")
                except Subject.DoesNotExist:
                    messages.error(request, "✗ Subject not found")
                except Exception as e:
                    messages.error(request, f"An error occurred: {str(e)}")
    
    return render(request, 'attendance/scan.html', context)

@login_required
def manual_entry(request):
    if request.method == 'POST':
        try:
            student_id = request.POST.get('student_id')
            subject_id = request.POST.get('subject_id')
            date = request.POST.get('date')
            time_in_str = request.POST.get('time_in')
            time_out_str = request.POST.get('time_out')
            status = request.POST.get('status', 'PRESENT')
            skip_validation = request.POST.get('skip_validation') == 'on'  # Admin override option
            
            student = Student.objects.get(id=student_id)
            subject = Subject.objects.get(id=subject_id)
            
            attendance_date = datetime.strptime(date, '%Y-%m-%d').date()
            
            # Parse time_in
            if time_in_str:
                try:
                    time_in = datetime.strptime(time_in_str, '%H:%M').time().replace(second=0, microsecond=0)
                except ValueError:
                    try:
                        time_in = datetime.strptime(time_in_str, '%H:%M:%S').time().replace(second=0, microsecond=0)
                    except ValueError:
                        messages.error(request, f"Invalid time_in format: {time_in_str}. Use HH:MM format.")
                        context = {
                            'students': Student.objects.all(),
                            'subjects': Subject.objects.filter(is_active=True),
                        }
                        return render(request, 'attendance/manual_entry.html', context)
            else:
                # Use current time if not provided
                now_time = timezone.now().time()
                time_in = now_time.replace(second=0, microsecond=0)
            
            # Parse time_out (optional)
            time_out = None
            if time_out_str:
                try:
                    time_out = datetime.strptime(time_out_str, '%H:%M').time().replace(second=0, microsecond=0)
                except ValueError:
                    try:
                        time_out = datetime.strptime(time_out_str, '%H:%M:%S').time().replace(second=0, microsecond=0)
                    except ValueError:
                        messages.error(request, f"Invalid time_out format: {time_out_str}. Use HH:MM format.")
                        context = {
                            'students': Student.objects.all(),
                            'subjects': Subject.objects.filter(is_active=True),
                        }
                        return render(request, 'attendance/manual_entry.html', context)
            
            settings = SystemSettings.get_settings()
            
            # Validate attendance time and date using time_in (unless admin chooses to skip)
            if not skip_validation:
                is_valid, error_message, schedule = validate_attendance_time(
                    subject, attendance_date, time_in, settings
                )
                
                if not is_valid:
                    messages.error(request, f"Error: {error_message}")
                    context = {
                        'students': Student.objects.all(),
                        'subjects': Subject.objects.filter(is_active=True),
                    }
                    return render(request, 'attendance/manual_entry.html', context)
            
            # Use transaction to prevent duplicates
            with transaction.atomic():
                # Get or create per student/subject/date and schedule slot (if detected)
                get_or_create_kwargs = {
                    'student': student,
                    'subject': subject,
                    'date': attendance_date,
                }
                if not skip_validation and 'schedule' in locals() and schedule:
                    get_or_create_kwargs['schedule'] = schedule
                else:
                    get_or_create_kwargs['schedule'] = None

                # Use select_for_update to lock the row and prevent race conditions
                existing, created = Attendance.objects.select_for_update().get_or_create(
                    **get_or_create_kwargs,
                    defaults={
                        'time': time_in,
                        'time_in': time_in,
                        'time_out': time_out,
                        'status': status
                    }
                )
                
                if not created:
                    # Update existing attendance - prevent duplicate time_in/time_out
                    updated = False
                    if existing.time_in != time_in:
                        existing.time = time_in  # Keep for backward compatibility
                        existing.time_in = time_in
                        updated = True
                    if time_out and existing.time_out != time_out:
                        existing.time_out = time_out
                        updated = True
                    if existing.status != status:
                        existing.status = status
                        updated = True

                    if updated:
                        existing.save()
                        messages.success(request, "Attendance updated successfully!")
                        # Forward after commit
                        def _post_commit_manual_update(att_id):
                            try:
                                att = Attendance.objects.select_related('student', 'subject').get(id=att_id)
                                payload = {
                                    'student_rfid': att.student.rfid_id,
                                    'student_id': getattr(att.student, 'student_id', None),
                                    'student_name': att.student.name,
                                    'subject_code': att.subject.code if att.subject else None,
                                    'date': att.date.strftime('%Y-%m-%d'),
                                    'time_in': att.time_in.strftime('%H:%M') if att.time_in else None,
                                    'time_out': att.time_out.strftime('%H:%M') if att.time_out else None,
                                    'status': att.status,
                                    'action': 'manual_update'
                                }
                                send_attendance_to_hosts_async(payload)
                            except Exception:
                                logger.exception('Failed to enqueue attendance forward for manual update')
                        try:
                            transaction.on_commit(lambda att_id=existing.id: _post_commit_manual_update(att_id))
                        except Exception:
                            logger.exception('Failed to register post-commit manual update forwarder')
                    else:
                        messages.info(request, "Attendance already exists with the same data. No duplicate created.")
                else:
                    messages.success(request, "Attendance recorded successfully!")
                    # Forward after commit
                    def _post_commit_manual_create(stu_id, subj_id, att_date, tin, tout, stat):
                        try:
                            payload = {
                                'student_rfid': student.rfid_id,
                                'student_id': getattr(student, 'student_id', None),
                                'student_name': student.name,
                                'subject_code': subject.code,
                                'date': attendance_date.strftime('%Y-%m-%d'),
                                'time_in': time_in.strftime('%H:%M') if time_in else None,
                                'time_out': time_out.strftime('%H:%M') if time_out else None,
                                'status': status,
                                'action': 'manual_create'
                            }
                            send_attendance_to_hosts_async(payload)
                        except Exception:
                            logger.exception('Failed to enqueue attendance forward for manual create')
                    try:
                        transaction.on_commit(lambda: _post_commit_manual_create(student.id, subject.id, attendance_date, time_in, time_out, status))
                    except Exception:
                        logger.exception('Failed to register post-commit manual create forwarder')
                    
                    # Check and send warning email if status is ABSENT
                    if status == 'ABSENT':
                        try:
                            transaction.on_commit(lambda s=student, sub=subject: run_async(check_and_send_warning_email, s, sub))
                        except Exception:
                            logger.exception('Failed to register post-commit manual warning email')
            return redirect('scan')
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
    
    context = {
        'students': Student.objects.all(),
        'subjects': Subject.objects.filter(is_active=True),
    }
    return render(request, 'attendance/manual_entry.html', context)

# Daily Attendance Logs
@login_required
def attendance_logs(request):
    subject_id = request.GET.get('subject_id', '')
    date_filter = request.GET.get('date', timezone.now().strftime('%Y-%m-%d'))
    
    try:
        filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
    except:
        filter_date = timezone.now().date()
    
    # Filter by user's accessible courses or adviser's students
    attendances = filter_current_year_attendance(Attendance.objects.filter(date=filter_date).select_related('student', 'subject'), request)
    # Use the new helper function to filter by adviser's students
    attendances = filter_by_adviser_students(attendances, request.user, student_field='student')
    
    subject_id_int = None
    if subject_id:
        try:
            subject_id_int = int(subject_id)
            # Security check: ensure subject is accessible
            if not (request.user.is_superuser or request.user.is_staff):
                subject = Subject.objects.filter(id=subject_id_int).first()
                if subject:
                    # Check if subject is accessible based on user role
                    is_accessible = False
                    if hasattr(request.user, 'adviser_profile'):
                        # For advisers: check if subject is created by them OR their students are enrolled
                        adviser = request.user.adviser_profile
                        if subject.adviser == adviser:
                            is_accessible = True
                        else:
                            # Check if any of adviser's students are enrolled in this subject
                            adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
                            if StudentSubject.objects.filter(subject=subject, student_id__in=adviser_student_ids).exists():
                                is_accessible = True
                    else:
                        # For other users: check accessible courses
                        accessible_courses = get_user_accessible_courses(request.user)
                        if subject.course and subject.course in accessible_courses:
                            is_accessible = True
                    
                    if not is_accessible:
                        messages.error(request, "You don't have permission to view this subject's attendance.")
                        return redirect('attendance_logs')
            attendances = attendances.filter(subject_id=subject_id_int)
        except (ValueError, TypeError):
            pass
    
        # Get all students enrolled in the subject (if filtered)
        if subject_id_int:
            enrolled_students = StudentSubject.objects.filter(subject_id=subject_id_int).values_list('student_id', flat=True)
            all_students = Student.objects.filter(id__in=enrolled_students)
            
            # Filter by adviser's students or accessible courses
            if request.user.is_superuser or request.user.is_staff:
                pass  # Show all students
            elif hasattr(request.user, 'adviser_profile'):
                # Advisers see all their assigned students enrolled in the subject
                adviser = request.user.adviser_profile
                adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
                all_students = all_students.filter(id__in=adviser_student_ids)
            else:
                # Other users filter by accessible courses
                accessible_courses = get_user_accessible_courses(request.user)
                if accessible_courses.exists():
                    all_students = all_students.filter(course__in=accessible_courses)
                else:
                    all_students = all_students.none()
        
        # Create attendance records for absent students, unless a holiday is set for this date/subject
        # Check for holiday events that are global or specific to this subject
        is_holiday = False
        try:
            is_holiday = CalendarEvent.objects.filter(date=filter_date, event_type='holiday').filter(
                Q(subject__isnull=True) | Q(subject_id=subject_id_int)
            ).exists()
        except Exception:
            is_holiday = False

        if is_holiday:
            messages.info(request, 'Holiday detected for this date. Absences will not be created for this subject.')
            absent_students = []
        else:
            present_student_ids = attendances.values_list('student_id', flat=True)
            absent_students = all_students.exclude(id__in=present_student_ids)

            for student in absent_students:
                attendance, created = Attendance.objects.get_or_create(
                    student=student,
                    subject_id=subject_id_int,
                    date=filter_date,
                    schedule=None,
                    defaults={'status': 'ABSENT'}
                )
                # Check and send warning email if attendance was just created as ABSENT
                if created and attendance.status == 'ABSENT':
                    subject = Subject.objects.get(id=subject_id_int)
                    check_and_send_warning_email(student, subject)
        
        attendances = filter_current_year_attendance(Attendance.objects.filter(date=filter_date, subject_id=subject_id_int).select_related('student', 'subject'), request)
        # Use the new helper function to filter by adviser's students
        attendances = filter_by_adviser_students(attendances, request.user, student_field='student')
    
    attendances = attendances.order_by('student__name')
    
    stats = {
        'present': attendances.filter(status='PRESENT').count(),
        'absent': attendances.filter(status='ABSENT').count(),
        'late': attendances.filter(status='LATE').count(),
        'total': attendances.count(),
    }
    
    # Filter subjects by adviser first, then by courses
    subjects = filter_subjects_by_user(request.user)
    subjects = filter_by_user_courses(subjects.filter(is_active=True), request.user, course_field='course')
    
    context = {
        'attendances': attendances,
        'subjects': subjects,
        'selected_subject_id': subject_id,
        'date_filter': filter_date.strftime('%Y-%m-%d'),
        'stats': stats,
    }
    return render(request, 'attendance/attendance_logs.html', context)

@login_required
def attendance_logs_export_csv(request):
    subject_id = request.GET.get('subject_id', '')
    date_filter = request.GET.get('date', timezone.now().strftime('%Y-%m-%d'))
    
    try:
        filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
    except:
        filter_date = timezone.now().date()
    
    # Filter by user's accessible courses or adviser's students (same logic as attendance_logs view)
    attendances = filter_current_year_attendance(Attendance.objects.filter(date=filter_date).select_related('student', 'subject'), request)
    # Use the new helper function to filter by adviser's students
    attendances = filter_by_adviser_students(attendances, request.user, student_field='student')
    
    subject_id_int = None
    if subject_id:
        try:
            subject_id_int = int(subject_id)
            # Security check: ensure subject is accessible (same as attendance_logs view)
            if not (request.user.is_superuser or request.user.is_staff):
                subject = Subject.objects.filter(id=subject_id_int).first()
                if subject:
                    # Check if subject is accessible based on user role
                    is_accessible = False
                    if hasattr(request.user, 'adviser_profile'):
                        # For advisers: check if subject is created by them OR their students are enrolled
                        adviser = request.user.adviser_profile
                        if subject.adviser == adviser:
                            is_accessible = True
                        else:
                            # Check if any of adviser's students are enrolled in this subject
                            adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
                            if StudentSubject.objects.filter(subject=subject, student_id__in=adviser_student_ids).exists():
                                is_accessible = True
                    else:
                        # For other users: check accessible courses
                        accessible_courses = get_user_accessible_courses(request.user)
                        if subject.course and subject.course in accessible_courses:
                            is_accessible = True
                    
                    if not is_accessible:
                        # Return empty CSV if not accessible
                        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
                        response['Content-Disposition'] = f'attachment; filename="attendance_log_{filter_date}.csv"'
                        writer = csv.writer(response)
                        writer.writerow(['Student ID', 'Student Name', 'Subject', 'Time In', 'Time Out', 'Status'])
                        return response
            
            attendances = attendances.filter(subject_id=subject_id_int)
        except (ValueError, TypeError):
            pass
    
    # Order by student name
    attendances = attendances.order_by('student__name')
    
    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = f'attachment; filename="attendance_log_{filter_date}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Student ID', 'Student Name', 'Subject', 'Time In', 'Time Out', 'Status'])
    
    # Write data rows
    for att in attendances:
        if not att.student:
            continue
            
        time_in_str = '--:--'
        if att.time_in:
            time_in_str = att.time_in.strftime('%I:%M %p')
        elif att.time:
            time_in_str = att.time.strftime('%I:%M %p')
        
        time_out_str = '--:--'
        if att.time_out:
            time_out_str = att.time_out.strftime('%I:%M %p')
        
        subject_code = att.subject.code if att.subject else 'N/A'
        
        writer.writerow([
            att.student.rfid_id or '',
            att.student.name or '',
            subject_code,
            time_in_str,
            time_out_str,
            att.status or '',
        ])
    
    return response

# Student Attendance Summary
@login_required
@login_required
def student_attendance_summary(request, student_id=None):
    """
    Display all subjects with their enrolled students for a given academic year and semester.
    """
    # Get unique academic years and semesters for filter dropdowns
    academic_years = list(StudentSubject.objects.values_list('academic_year', flat=True).distinct().order_by('-academic_year'))
    semesters = list(StudentSubject.objects.values_list('semester', flat=True).distinct().order_by('semester'))

    default_ay = academic_years[0] if academic_years else '2025-2026'
    academic_year = request.GET.get('academic_year', default_ay)
    semester = request.GET.get('semester', '1st Semester')
    
    # Prepare data for each subject with enrolled students
    subjects_data = []
    total_enrollments = 0
    
    # First, get all enrollments for the selected academic year and semester
    all_enrollments = StudentSubject.objects.filter(
        academic_year=academic_year,
        semester=semester
    ).select_related('student', 'student__course', 'student__adviser', 'subject')
    
    # Get accessible subjects based on user permissions (includes subjects where adviser's students are enrolled)
    # Only include subjects that have enrollments in this academic year/semester
    subject_ids_with_enrollments = all_enrollments.values_list('subject_id', flat=True).distinct()
    subjects = filter_subjects_by_user(request.user).filter(
        is_active=True,
        id__in=subject_ids_with_enrollments
    )

    # Note: We don't filter enrollments by adviser's students here because
    # the subjects queryset already includes only subjects accessible to the adviser
    # (their own subjects, subjects their students are enrolled in, and subjects taught by their instructors)
    # So we want to show ALL students enrolled in those subjects, not just the adviser's students
    
    # Exclude the adviser's own student profile if they are also a student
    if hasattr(request.user, 'student_profile'):
        all_enrollments = all_enrollments.exclude(student=request.user.student_profile)
    
    # Group enrollments by subject
    enrollments_by_subject = {}
    for enrollment in all_enrollments:
        subject_id = enrollment.subject.id
        if subject_id not in enrollments_by_subject:
            enrollments_by_subject[subject_id] = []
        enrollments_by_subject[subject_id].append(enrollment)
    
    # Build mapping of student -> enrolled subject ids for the selected academic year/semester
    student_subject_map = {}
    student_ids = set()
    subject_ids = set()
    for enrollment in all_enrollments:
        sid = enrollment.student.id
        student_ids.add(sid)
        sid_subj_set = student_subject_map.setdefault(sid, set())
        sid_subj_set.add(enrollment.subject.id)
        subject_ids.add(enrollment.subject.id)
    
    # Efficiently compute absence counts per student across their enrolled subjects
    absent_counts = {}
    if student_ids and subject_ids:
        attendance_qs = Attendance.objects.filter(
            student_id__in=student_ids,
            subject_id__in=subject_ids,
            status='ABSENT'
        ).values('student_id').annotate(absent_count=Count('id'))
        for item in attendance_qs:
            absent_counts[item['student_id']] = item['absent_count']
    
    for subject in subjects.order_by('code'):
        # Get enrolled students for this subject
        enrollments = enrollments_by_subject.get(subject.id, [])
        
        # Get students list
        students_list = []
        for enrollment in enrollments:
            students_list.append({
                'student': enrollment.student,
                'enrollment': enrollment,
                'absent_count': absent_counts.get(enrollment.student.id, 0),
            })
        
        enrollment_count = len(students_list)
        
        if enrollment_count > 0:
            total_enrollments += enrollment_count
            
            subjects_data.append({
                'subject': subject,
                'students': students_list,
                'enrollment_count': enrollment_count,
            })
    
    # Calculate statistics
    total_subjects = len(subjects_data)
    avg_enrollments = round(total_enrollments / total_subjects, 1) if total_subjects > 0 else 0
    
    context = {
        'subjects_data': subjects_data,
        'academic_year': academic_year,
        'semester': semester,
        'total_subjects': total_subjects,
        'total_enrollments': total_enrollments,
        'avg_enrollments': avg_enrollments,
        'academic_years': academic_years,
        'semesters': semesters,
    }
    return render(request, 'attendance/student_summary.html', context)

# End of Semester Report
@login_required
def semester_report(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    
    # Permission check: advisers can only view reports for their assigned students
    if not (request.user.is_superuser or request.user.is_staff):
        if hasattr(request.user, 'adviser_profile'):
            if student.adviser != request.user.adviser_profile:
                messages.error(request, "You don't have permission to view this student's report.")
                return redirect('student_summary')
        else:
            # Other users can only view their own report
            if hasattr(request.user, 'student_profile'):
                if student != request.user.student_profile:
                    messages.error(request, "You don't have permission to view this student's report.")
                    return redirect('student_view')
            else:
                messages.error(request, "You don't have permission to view student reports.")
                return redirect('dashboard')
    
    academic_year = request.GET.get('academic_year', '2025-2026')
    semester = request.GET.get('semester', '1st Semester')
    
    # Get all attendances for this student in the semester
    student_subjects = StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).select_related('subject')
    
    report_data = []
    total_days = 0
    total_present = 0
    total_absent = 0
    missed_dates = {}
    
    for ss in student_subjects:
        attendances = Attendance.objects.filter(
            student=student,
            subject=ss.subject
        )
        
        subject_days = attendances.count()
        subject_present = attendances.filter(status='PRESENT').count()
        subject_absent = attendances.filter(status='ABSENT').count()
        
        # Get missed dates
        missed = attendances.filter(status='ABSENT').values_list('date', flat=True)
        missed_dates[ss.subject.code] = list(missed)
        
        report_data.append({
            'subject': ss.subject,
            'total_days': subject_days,
            'present': subject_present,
            'absent': subject_absent,
            'percentage': round((subject_present / subject_days * 100) if subject_days > 0 else 0, 1),
        })
        
        total_days += subject_days
        total_present += subject_present
        total_absent += subject_absent
    
    context = {
        'student': student,
        'report_data': report_data,
        'total_days': total_days,
        'total_present': total_present,
        'total_absent': total_absent,
        'total_percentage': round((total_present / total_days * 100) if total_days > 0 else 0, 1),
        'missed_dates': missed_dates,
        'academic_year': academic_year,
        'semester': semester,
    }
    return render(request, 'attendance/semester_report.html', context)

# Email Notification
@login_required
def email_preview(request, student_id):
    student = get_object_or_404(Student, id=student_id)
    
    # Permission check: advisers can only view/preview emails for their assigned students
    if not (request.user.is_superuser or request.user.is_staff):
        if hasattr(request.user, 'adviser_profile'):
            if student.adviser != request.user.adviser_profile:
                messages.error(request, "You don't have permission to view this student's email preview.")
                return redirect('student_summary')
        else:
            # Other users can only view their own email preview
            if hasattr(request.user, 'student_profile'):
                if student != request.user.student_profile:
                    messages.error(request, "You don't have permission to view this student's email preview.")
                    return redirect('student_view')
            else:
                messages.error(request, "You don't have permission to view email previews.")
                return redirect('dashboard')
    
    academic_year = request.GET.get('academic_year', '2025-2026')
    semester = request.GET.get('semester', '1st Semester')
    
    # Check if email notifications are enabled
    settings = SystemSettings.get_settings()
    if not settings.email_notifications_enabled:
        messages.warning(request, "Email notifications are currently disabled in system settings.")
        return redirect('student_summary')
    
    # Note: Reports are sent to all students regardless of email_opt_in preference
    # The email_opt_in setting applies to alerts, warnings, and confirmations only
    
    # Get report data (similar to semester_report)
    student_subjects = StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).select_related('subject')
    
    total_days = 0
    total_present = 0
    total_absent = 0
    missed_subjects = []
    
    for ss in student_subjects:
        attendances = Attendance.objects.filter(
            student=student,
            subject=ss.subject
        )
        
        subject_days = attendances.count()
        subject_present = attendances.filter(status='PRESENT').count()
        subject_absent = attendances.filter(status='ABSENT').count()
        
        if subject_absent > 0:
            missed_subjects.append({
                'subject': ss.subject.code,
                'days': subject_absent,
            })
        
        total_days += subject_days
        total_present += subject_present
        total_absent += subject_absent
    
    if request.method == 'POST':
        email_to = request.POST.get('email_to', student.email)
        email_cc = request.POST.get('email_cc', '')
        email_bcc = request.POST.get('email_bcc', '')
        subject_line = request.POST.get('subject', f'Attendance Report - {semester} AY {academic_year}')
        message_body = request.POST.get('message_body', '')
        
        # Send email using the email utility
        success, email_log, error_message = send_attendance_email(
            student=student,
            email_to=email_to,
            subject=subject_line,
            message_body=message_body,
            email_type='SEMESTER',
            email_cc=email_cc if email_cc else None,
            email_bcc=email_bcc if email_bcc else None,
        )
        
        if success:
            # Check if it was a duplicate
            if error_message and 'Duplicate' in error_message:
                messages.warning(request, f"Email was not sent - duplicate detected. {error_message}")
            else:
                messages.success(request, f"Email sent successfully to {email_to}!")
            return redirect('email_logs')
        else:
            messages.error(request, f"Failed to send email: {error_message}")
    
    # Generate default message
    default_message = f"""Dear {student.name},

This is your attendance summary for {semester}, Academic Year {academic_year}.

Total Class Days : {total_days}
Present Days     : {total_present} ({round((total_present/total_days*100) if total_days > 0 else 0, 1)}%)
Absent Days      : {total_absent} ({round((total_absent/total_days*100) if total_days > 0 else 0, 1)}%)

"""
    
    if missed_subjects:
        default_message += "Missed Subjects:\n"
        for ms in missed_subjects:
            default_message += f"- {ms['subject']} : {ms['days']} days\n"
        default_message += "\n"
    
    default_message += """Please contact your instructor for concerns.

Regards,
RFID Attendance Monitoring System
University Attendance Office"""
    
    context = {
        'student': student,
        'email_to': student.email,
        'subject': f'Attendance Report - {semester} AY {academic_year}',
        'message_body': default_message,
        'total_days': total_days,
        'total_present': total_present,
        'total_absent': total_absent,
        'missed_subjects': missed_subjects,
        'academic_year': academic_year,
        'semester': semester,
    }
    return render(request, 'attendance/email_preview.html', context)

@login_required
def bulk_send_emails(request):
    """
    Send email reports to multiple students at once.
    """
    if request.method != 'POST':
        messages.error(request, "Invalid request method.")
        return redirect('student_summary')
    
    # Check if email notifications are enabled
    settings = SystemSettings.get_settings()
    if not settings.email_notifications_enabled:
        messages.warning(request, "Email notifications are currently disabled in system settings. Please enable them in Settings to send emails.")
        return redirect('student_summary')
    
    student_ids = request.POST.getlist('student_ids')
    academic_year = request.POST.get('academic_year', '2025-2026')
    semester = request.POST.get('semester', '1st Semester')
    
    if not student_ids:
        messages.error(request, "Please select at least one student.")
        return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")
    
    # Get students (with permission check)
    if request.user.is_superuser or request.user.is_staff:
        students = Student.objects.filter(id__in=student_ids)
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers can send emails to their assigned students
        adviser = request.user.adviser_profile
        students = Student.objects.filter(
            id__in=student_ids,
            adviser=adviser
        )
    else:
        # Other users filter by accessible courses
        accessible_courses = get_user_accessible_courses(request.user)
        students = Student.objects.filter(id__in=student_ids, course__in=accessible_courses)
    
    if not students.exists():
        messages.error(request, "No accessible students found.")
        return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")
    
    # Prepare email tasks for bulk sending
    email_tasks = []
    failed_students = []
    
    for student in students:
        # Note: Reports are sent to all students regardless of email_opt_in preference
        # Other email types (alerts, warnings) still respect the opt-in setting
        try:
            # Get report data for this student
            student_subjects = StudentSubject.objects.filter(
                student=student,
                academic_year=academic_year,
                semester=semester
            ).select_related('subject')
            
            total_days = 0
            total_present = 0
            total_absent = 0
            missed_subjects = []
            
            for ss in student_subjects:
                attendances = Attendance.objects.filter(
                    student=student,
                    subject=ss.subject
                )
                
                subject_days = attendances.count()
                subject_present = attendances.filter(status='PRESENT').count()
                subject_absent = attendances.filter(status='ABSENT').count()
                
                if subject_absent > 0:
                    missed_subjects.append({
                        'subject': ss.subject.code,
                        'days': subject_absent,
                    })
                
                total_days += subject_days
                total_present += subject_present
                total_absent += subject_absent
            
            # Generate email message
            default_message = f"""Dear {student.name},

This is your attendance summary for {semester}, Academic Year {academic_year}.

Total Class Days : {total_days}
Present Days     : {total_present} ({round((total_present/total_days*100) if total_days > 0 else 0, 1)}%)
Absent Days      : {total_absent} ({round((total_absent/total_days*100) if total_days > 0 else 0, 1)}%)

"""
            
            if missed_subjects:
                default_message += "Missed Subjects:\n"
                for ms in missed_subjects:
                    default_message += f"- {ms['subject']} : {ms['days']} days\n"
                default_message += "\n"
            
            default_message += """Please contact your instructor for concerns.

Regards,
RFID Attendance Monitoring System
University Attendance Office"""
            
            # Add to email tasks list
            email_tasks.append((
                student,
                student.email,
                f'Attendance Report - {semester} AY {academic_year}',
                default_message,
                {'email_type': 'SEMESTER'}
            ))
        
        except Exception as e:
            failed_students.append(f"{student.name} ({str(e)})")
    
    # Send all emails using threaded bulk sending (max 5 concurrent workers)
    success_count, failed_count, results = send_emails_bulk(email_tasks, max_workers=5, silent=False)
    
    # Collect failed students from results
    for i, (success, email_log, error_message) in enumerate(results):
        if not success and email_log:
            failed_students.append(f"{email_log.student.name} ({error_message})")
    
    # Show success/error messages
    if success_count > 0:
        messages.success(request, f"Successfully sent {success_count} email report(s)!")
    if failed_count > 0:
        error_msg = f"Failed to send {failed_count} email(s): " + "; ".join(failed_students[:5])
        if len(failed_students) > 5:
            error_msg += f" and {len(failed_students) - 5} more..."
        messages.error(request, error_msg)
    
    return redirect(f"{reverse('student_summary')}?academic_year={academic_year}&semester={semester}")

@login_required
def email_logs(request):
    email_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    logs = EmailLog.objects.select_related('student', 'student__course').all()
    
    # Filter by adviser's students
    if request.user.is_superuser or request.user.is_staff:
        pass  # Show all logs
    elif hasattr(request.user, 'adviser_profile'):
        # Advisers see email logs for their assigned students
        adviser = request.user.adviser_profile
        adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
        logs = logs.filter(student_id__in=adviser_student_ids)
    elif hasattr(request.user, 'student_profile'):
        # Students see only their own email logs
        logs = logs.filter(student=request.user.student_profile)
    else:
        # Other users filter by accessible courses
        accessible_courses = get_user_accessible_courses(request.user)
        if accessible_courses.exists():
            logs = logs.filter(student__course__in=accessible_courses)
        else:
            logs = logs.none()
    
    if email_type:
        logs = logs.filter(email_type=email_type)
    
    if status:
        logs = logs.filter(status=status)
    
    if date_from:
        try:
            logs = logs.filter(created_at__gte=datetime.strptime(date_from, '%Y-%m-%d'))
        except Exception:
            pass
    
    if date_to:
        try:
            logs = logs.filter(created_at__lte=datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1))
        except Exception:
            pass
    
    logs = logs.order_by('-created_at')
    
    stats = {
        'total_sent': logs.filter(status='SENT').count(),
        'total_failed': logs.filter(status='FAILED').count(),
        'total_pending': logs.filter(status='PENDING').count(),
    }
    
    # Pagination
    paginator = Paginator(logs, 50)  # Show 50 logs per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'logs': page_obj,
        'email_type': email_type,
        'status': status,
        'date_from': date_from,
        'date_to': date_to,
        'stats': stats,
    }
    return render(request, 'attendance/email_logs.html', context)

@login_required
def email_logs_export_csv(request):
    """Export email logs to CSV"""
    email_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    logs = EmailLog.objects.select_related('student', 'student__course').all()
    
    # Filter by adviser's students (same logic as email_logs view)
    if request.user.is_superuser or request.user.is_staff:
        pass  # Show all logs
    elif hasattr(request.user, 'adviser_profile'):
        adviser = request.user.adviser_profile
        adviser_student_ids = Student.objects.filter(adviser=adviser).values_list('id', flat=True)
        logs = logs.filter(student_id__in=adviser_student_ids)
    elif hasattr(request.user, 'student_profile'):
        logs = logs.filter(student=request.user.student_profile)
    else:
        accessible_courses = get_user_accessible_courses(request.user)
        if accessible_courses.exists():
            logs = logs.filter(student__course__in=accessible_courses)
        else:
            logs = logs.none()
    
    if email_type:
        logs = logs.filter(email_type=email_type)
    
    if status:
        logs = logs.filter(status=status)
    
    if date_from:
        try:
            logs = logs.filter(created_at__gte=datetime.strptime(date_from, '%Y-%m-%d'))
        except Exception:
            pass
    
    if date_to:
        try:
            logs = logs.filter(created_at__lte=datetime.strptime(date_to, '%Y-%m-%d') + timedelta(days=1))
        except Exception:
            pass
    
    logs = logs.order_by('-created_at')
    
    # Create CSV response
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="email_logs_{timezone.now().strftime("%Y%m%d_%H%M%S")}.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Date Sent', 'Student Name', 'Student ID', 'Email Type', 'Email To', 'Status', 'Subject', 'Error Message'])
    
    for log in logs:
        sent_date = log.sent_at.strftime('%Y-%m-%d %H:%M:%S') if log.sent_at else log.created_at.strftime('%Y-%m-%d %H:%M:%S')
        writer.writerow([
            sent_date,
            log.student.name,
            log.student.student_id or 'N/A',
            log.get_email_type_display(),
            log.email_to,
            log.get_status_display(),
            log.subject,
            log.error_message or ''
        ])
    
    return response

@login_required
def email_resend(request, log_id):
    log = get_object_or_404(EmailLog, id=log_id)
    
    if request.method == 'POST':
        # Resend email using the email utility
        success, error_message = resend_email(log)
        
        if success:
            messages.success(request, "Email resent successfully!")
        else:
            messages.error(request, f"Failed to resend: {error_message}")
    
    return redirect('email_logs')

# System Settings
@login_required
@login_required
def settings_view(request):
    settings = SystemSettings.get_settings()
    
    if request.method == 'POST':
        try:
            # Parse and validate dates
            semester_start_date_str = request.POST.get('semester_start_date')
            semester_end_date_str = request.POST.get('semester_end_date')
            academic_year_start_date_str = request.POST.get('academic_year_start_date')
            academic_year_end_date_str = request.POST.get('academic_year_end_date')
            
            if semester_start_date_str:
                settings.semester_start_date = datetime.strptime(semester_start_date_str, '%Y-%m-%d').date()
            if semester_end_date_str:
                settings.semester_end_date = datetime.strptime(semester_end_date_str, '%Y-%m-%d').date()
            if academic_year_start_date_str:
                settings.academic_year_start_date = datetime.strptime(academic_year_start_date_str, '%Y-%m-%d').date()
            if academic_year_end_date_str:
                settings.academic_year_end_date = datetime.strptime(academic_year_end_date_str, '%Y-%m-%d').date()
            
            # Validate that end date is after start date
            if settings.semester_start_date and settings.semester_end_date:
                if settings.semester_end_date < settings.semester_start_date:
                    messages.error(request, "Semester end date must be after start date.")
                    return render(request, 'attendance/settings.html', {'settings': settings})
            if settings.academic_year_start_date and settings.academic_year_end_date:
                if settings.academic_year_end_date < settings.academic_year_start_date:
                    messages.error(request, "Academic year end date must be after start date.")
                    return render(request, 'attendance/settings.html', {'settings': settings})
            
            # Parse and validate times
            class_start_time_str = request.POST.get('class_start_time')
            class_end_time_str = request.POST.get('class_end_time')
            
            if class_start_time_str:
                # Handle both HH:MM and HH:MM:SS formats
                if len(class_start_time_str.split(':')) == 2:
                    settings.class_start_time = datetime.strptime(class_start_time_str, '%H:%M').time()
                else:
                    settings.class_start_time = datetime.strptime(class_start_time_str, '%H:%M:%S').time()
            
            if class_end_time_str:
                # Handle both HH:MM and HH:MM:SS formats
                if len(class_end_time_str.split(':')) == 2:
                    settings.class_end_time = datetime.strptime(class_end_time_str, '%H:%M').time()
                else:
                    settings.class_end_time = datetime.strptime(class_end_time_str, '%H:%M:%S').time()
            
            # Validate that end time is after start time
            if settings.class_start_time and settings.class_end_time:
                if settings.class_end_time <= settings.class_start_time:
                    messages.error(request, "Class end time must be after start time.")
                    return render(request, 'attendance/settings.html', {'settings': settings})
            
            # Parse integer fields with validation
            grace_period = request.POST.get('grace_period_minutes', '15')
            late_threshold = request.POST.get('late_threshold_minutes', '30')
            absent_threshold = request.POST.get('absent_threshold_percent', '50')
            send_warnings = request.POST.get('send_warnings_after', '3')
            data_retention = request.POST.get('data_retention_years', '5')
            early_attendance = request.POST.get('early_attendance_minutes', '30')
            late_attendance = request.POST.get('late_attendance_minutes', '60')
            timeout_before = request.POST.get('timeout_before_minutes', '15')
            questions_per_page = request.POST.get('questions_per_page', '50')
            default_question_points = request.POST.get('default_question_points', '1')
            
            settings.grace_period_minutes = int(grace_period) if grace_period else 15
            settings.late_threshold_minutes = int(late_threshold) if late_threshold else 30
            settings.absent_threshold_percent = int(absent_threshold) if absent_threshold else 50
            settings.send_warnings_after = int(send_warnings) if send_warnings else 3
            settings.data_retention_years = int(data_retention) if data_retention else 5
            settings.early_attendance_minutes = int(early_attendance) if early_attendance else 30
            settings.late_attendance_minutes = int(late_attendance) if late_attendance else 60
            settings.timeout_before_minutes = int(timeout_before) if timeout_before else 15
            settings.questions_per_page = int(questions_per_page) if questions_per_page else 50
            settings.default_question_points = int(default_question_points) if default_question_points else 1
            
            # Validate percentage range
            if settings.absent_threshold_percent < 0 or settings.absent_threshold_percent > 100:
                messages.error(request, "Absent threshold must be between 0 and 100.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            # Validate minimum values
            if settings.grace_period_minutes < 0:
                messages.error(request, "Grace period cannot be negative.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            if settings.late_threshold_minutes < 0:
                messages.error(request, "Late threshold cannot be negative.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            if settings.send_warnings_after < 1:
                messages.error(request, "Send warnings after must be at least 1.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            if settings.data_retention_years < 1:
                messages.error(request, "Data retention years must be at least 1.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            if settings.early_attendance_minutes < 0:
                messages.error(request, "Early attendance minutes cannot be negative.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            if settings.late_attendance_minutes < 0:
                messages.error(request, "Late attendance minutes cannot be negative.")
                return render(request, 'attendance/settings.html', {'settings': settings})

            if settings.timeout_before_minutes < 0:
                messages.error(request, "Time-out minutes cannot be negative.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            if settings.questions_per_page < 10 or settings.questions_per_page > 500:
                messages.error(request, "Questions per page must be between 10 and 500.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            if settings.default_question_points < 1 or settings.default_question_points > 100:
                messages.error(request, "Default question points must be between 1 and 100.")
                return render(request, 'attendance/settings.html', {'settings': settings})
            
            # Parse boolean fields
            settings.email_notifications_enabled = request.POST.get('email_notifications_enabled') == 'on'
            settings.auto_send_reports = request.POST.get('auto_send_reports') == 'on'
            settings.auto_backup_enabled = request.POST.get('auto_backup_enabled') == 'on'
            settings.enable_time_validation = request.POST.get('enable_time_validation') == 'on'
            settings.auto_archive_on_year_end = request.POST.get('auto_archive_on_year_end') == 'on'

            # Optional: current academic year label update
            current_year_label = request.POST.get('current_academic_year', '').strip()
            if current_year_label:
                settings.current_academic_year = current_year_label
            
            # Save settings
            settings.save()
            # Invalidate cache after saving
            invalidate_settings_cache()
            messages.success(request, "Settings saved successfully!")
            return redirect('settings')
            
        except ValueError as e:
            messages.error(request, f"Invalid date or time format: {str(e)}")
        except Exception as e:
            messages.error(request, f"Error saving settings: {str(e)}")
            import traceback
            traceback.print_exc()
    
    return render(request, 'attendance/settings.html', {'settings': settings})

@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
@require_http_methods(["POST"])
def update_default_points(request):
    """AJAX endpoint to update default question points"""
    try:
        new_points = int(request.POST.get('default_question_points', 1))
        
        # Validate range
        if new_points < 1 or new_points > 100:
            return JsonResponse({
                'success': False,
                'error': 'Points must be between 1 and 100'
            })
        
        # Get or create settings
        settings = SystemSettings.get_settings()
        settings.default_question_points = new_points
        settings.save()
        
        # Invalidate cache
        invalidate_settings_cache()
        
        return JsonResponse({
            'success': True,
            'message': f'Default points updated to {new_points}',
            'new_points': new_points
        })
        
    except ValueError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid points value'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@login_required
@require_http_methods(["POST"])
def semester_reset(request):
    """
    Reset data to begin a new semester.
    - Archives current academic year's attendance records
    - Deletes current academic year's student enrollments and enrollment requests
    - Updates rollover timestamp in system settings
    Only staff/superusers can perform this action.
    Returns JSON with counts of affected records.
    """
    if not (request.user.is_superuser or request.user.is_staff):
        return JsonResponse({
            'success': False,
            'error': 'Permission denied. Admin access required.'
        }, status=403)

    try:
        settings = get_cached_settings()
        active_year = settings.current_academic_year
        now = timezone.now()

        with transaction.atomic():
            # Archive current year's attendance
            attendance_qs = Attendance.objects.filter(academic_year=active_year, is_archived=False)
            archived_count = attendance_qs.update(is_archived=True, archive_year=active_year, archived_at=now)

            # Delete current year's student-subject enrollments
            ss_qs = StudentSubject.objects.filter(academic_year=active_year)
            ss_deleted, _ = ss_qs.delete()

            # Delete current year's enrollment requests (all statuses)
            er_qs = EnrollmentRequest.objects.filter(academic_year=active_year)
            er_deleted, _ = er_qs.delete()

            # Update settings timestamp and invalidate cache
            settings.last_semester_rollover_at = now
            settings.save(update_fields=["last_semester_rollover_at"]) 
            invalidate_settings_cache()

        return JsonResponse({
            'success': True,
            'message': 'Semester reset completed successfully.',
            'archived_attendance': archived_count,
            'deleted_student_subjects': ss_deleted,
            'deleted_enrollment_requests': er_deleted,
            'academic_year': active_year,
        })
    except Exception as e:
        logger.error(f"Semester reset failed: {e}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

# User Profile
@login_required
def profile_view(request):
    # Check if user has an adviser profile
    adviser = None
    try:
        adviser = request.user.adviser_profile
    except:
        pass
    
    if request.method == 'POST':
        if 'update_profile' in request.POST:
            request.user.first_name = request.POST.get('first_name', '')
            request.user.last_name = request.POST.get('last_name', '')
            request.user.email = request.POST.get('email', '')
            request.user.save()
            
            # Update adviser profile if exists
            if adviser:
                adviser.name = request.POST.get('adviser_name', adviser.name)
                adviser.department = request.POST.get('department', adviser.department)
                
                # Handle profile picture upload
                if 'profile_picture' in request.FILES:
                    adviser.profile_picture = request.FILES['profile_picture']
                
                adviser.save()
                messages.success(request, "Profile updated successfully!")
            else:
                messages.success(request, "Profile updated successfully!")
        
        elif 'remove_picture' in request.POST:
            if adviser and adviser.profile_picture:
                adviser.profile_picture.delete()
                adviser.save()
                messages.success(request, "Profile picture removed successfully!")
        
        elif 'change_password' in request.POST:
            old_password = request.POST.get('old_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')
            
            if not request.user.check_password(old_password):
                messages.error(request, "Old password is incorrect.")
            elif new_password != confirm_password:
                messages.error(request, "New passwords do not match.")
            elif len(new_password) < 8:
                messages.error(request, "Password must be at least 8 characters.")
            else:
                request.user.set_password(new_password)
                request.user.save()
                messages.success(request, "Password changed successfully!")
                return redirect('login')
    
    context = {
        'adviser': adviser,
    }
    return render(request, 'attendance/profile.html', context)

# Real-time Monitoring
@login_required
def live_monitor(request):
    subject_id = request.GET.get('subject_id')
    today = timezone.now().date()
    
    # Filter subjects by adviser first
    subjects_qs = filter_subjects_by_user(request.user).filter(is_active=True)
    
    active_subject = None
    if subject_id:
        active_subject = subjects_qs.filter(id=subject_id).first()
    
    if not active_subject:
        active_subject = subjects_qs.first()
    
    attendances = Attendance.objects.filter(date=today).select_related('student', 'subject')
    
    if active_subject:
        attendances = attendances.filter(subject=active_subject)
    else:
        # If no active subject, filter attendances to only show subjects accessible by user
        accessible_subject_ids = subjects_qs.values_list('id', flat=True)
        attendances = attendances.filter(subject_id__in=accessible_subject_ids)
    
    recent_activity = attendances.order_by('-time_in', '-time', '-created_at')[:10]
    
    stats = {
        'present': attendances.filter(status='PRESENT').count(),
        'absent': attendances.filter(status='ABSENT').count(),
        'late': attendances.filter(status='LATE').count(),
        'total': attendances.count(),
    }
    
    context = {
        'active_subject': active_subject,
        'subjects': subjects_qs,
        'recent_activity': recent_activity,
        'stats': stats,
        'current_time': timezone.now(),
    }
    return render(request, 'attendance/live_monitor.html', context)

@login_required
def live_monitor_api(request):
    """API endpoint for real-time updates"""
    subject_id = request.GET.get('subject_id')
    today = timezone.now().date()
    
    attendances = Attendance.objects.filter(date=today).select_related('student', 'subject')
    
    if subject_id:
        attendances = attendances.filter(subject_id=subject_id)
    
    recent = attendances.order_by('-time_in', '-time', '-created_at')[:5]
    
    data = {
        'stats': {
            'present': attendances.filter(status='PRESENT').count(),
            'absent': attendances.filter(status='ABSENT').count(),
            'late': attendances.filter(status='LATE').count(),
            'total': attendances.count(),
        },
        'recent_activity': [
            {
                'student_name': att.student.name,
                'subject': att.subject.code,
                'time': att.time_in.strftime('%I:%M %p') if att.time_in else (att.time.strftime('%I:%M %p') if att.time else '--:--'),
                'time_in': att.time_in.strftime('%I:%M %p') if att.time_in else None,
                'time_out': att.time_out.strftime('%I:%M %p') if att.time_out else None,
                'status': att.status,
            }
            for att in recent
        ],
        'timestamp': timezone.now().isoformat(),
    }
    
    return JsonResponse(data)

@login_required
def enrollment_requests_count_api(request):
    """API endpoint to get pending enrollment requests count"""
    try:
        # For staff/superuser, show all pending. For regular users, show their assigned students
        if request.user.is_staff or request.user.is_superuser:
            pending_count = EnrollmentRequest.objects.filter(status='PENDING').count()
        else:
            if hasattr(request.user, 'adviser_profile'):
                # Advisers see enrollment requests only for subjects where instructor belongs to this adviser
                adviser = request.user.adviser_profile
                pending_count = EnrollmentRequest.objects.filter(
                    status='PENDING',
                    subject__instructor__adviser=adviser
                ).count()
            else:
                pending_count = 0
        
        return JsonResponse({
            'pending_count': pending_count,
            'success': True
        })
    except Exception as e:
        return JsonResponse({
            'pending_count': 0,
            'success': False,
            'error': str(e)
        }, status=500)

# Mobile View
def mobile_scan(request):
    """Mobile-optimized RFID scan view"""
    active_subject = Subject.objects.filter(is_active=True).first()
    last_scan = Attendance.objects.select_related('student', 'subject').order_by('-created_at').first()
    
    context = {
        'subject': active_subject,
        'last_scan': last_scan,
    }
    
    if request.method == 'POST':
        rfid_id = request.POST.get('rfid_id', '').strip()
        student_id = request.POST.get('student_id', '').strip()
        
        if not rfid_id and not student_id:
            messages.error(request, "Please scan RFID card or enter Student ID.")
        else:
            try:
                if rfid_id:
                    student = Student.objects.get(rfid_id=rfid_id)
                else:
                    student = Student.objects.get(student_id=student_id)
                
                if active_subject:
                    # Check if student is enrolled in this subject (any semester/year)
                    enrollment = StudentSubject.objects.filter(
                        student=student,
                        subject=active_subject
                    ).first()
                    
                    if not enrollment:
                        # Get list of subjects student is enrolled in for better error message
                        student_subjects = StudentSubject.objects.filter(
                            student=student
                        ).select_related('subject').values_list('subject__code', 'subject__name')
                        
                        enrolled_list = ', '.join([f"{code} - {name}" for code, name in student_subjects]) if student_subjects else 'None'
                        
                        error_msg = (
                            f"✗ Enrollment Error: {student.name} (RFID: {rfid_id or student_id}) is not enrolled in {active_subject.code} - {active_subject.name}. "
                            f"Student's enrolled subjects: {enrolled_list if enrolled_list != 'None' else 'None (no enrollments found)'}"
                        )
                        
                        messages.error(request, error_msg)
                    else:
                        # Get current time in Manila timezone
                        now_manila = get_manila_now()
                        today = now_manila.date()
                        settings = SystemSettings.get_settings()
                        scan_time = now_manila.time()  # Use actual time with seconds for validation

                        # Check if student already has both time_in and time_out recorded for today
                        existing_attendance_check = Attendance.objects.filter(
                            student=student,
                            subject=active_subject,
                            date=today
                        ).first()

                        if existing_attendance_check and existing_attendance_check.time_in and existing_attendance_check.time_out:
                            # Student already has both time_in and time_out
                            time_in_str = existing_attendance_check.time_in.strftime('%I:%M %p')
                            time_out_str = existing_attendance_check.time_out.strftime('%I:%M %p')
                            messages.info(request, f"ℹ You already have time in and time out recorded for today. Time In: {time_in_str}, Time Out: {time_out_str}")
                        else:
                            # Validate attendance time and date
                            is_valid, error_message, schedule = validate_attendance_time(
                                active_subject, today, scan_time, settings
                            )

                            if not is_valid:
                                # Check if the error is about time window being closed
                                if "not allowed at this time" in error_message.lower() or "valid time window" in error_message.lower():
                                    messages.error(request, f"✗ The time is no longer available. {error_message}")
                                else:
                                    messages.error(request, f"✗ {error_message}")
                            else:
                                # Normalize time only when storing to database (remove seconds/microseconds)
                                stored_time = scan_time.replace(second=0, microsecond=0)

                                # Use transaction with locking to prevent duplicate records
                                with transaction.atomic():
                                    # Get or create attendance record - only ONE record per student/subject/date
                                    existing_attendance, created = Attendance.objects.select_for_update().get_or_create(
                                        student=student,
                                        subject=active_subject,
                                        date=today,
                                        defaults={
                                            'time': stored_time,
                                            'time_in': stored_time,
                                            'status': 'PRESENT'
                                        }
                                    )

                                    # Determine status based on time
                                    class_start = None
                                    if schedule:
                                        class_start = schedule.time_start
                                    elif active_subject.schedule_time_start:
                                        class_start = active_subject.schedule_time_start
                                    else:
                                        class_start = settings.class_start_time

                                    status = 'PRESENT'
                                    if class_start:
                                        scan_datetime = make_aware_datetime(today, scan_time)
                                        start_datetime = make_aware_datetime(today, class_start)

                                        # Calculate time difference in minutes
                                        time_diff = scan_datetime - start_datetime
                                        minutes_late = time_diff.total_seconds() / 60

                                        # Enhanced late determination using both grace_period and late_threshold settings
                                        # - Within grace_period_minutes: PRESENT
                                        # - Between grace_period and late_threshold_minutes: LATE
                                        # - Beyond late_threshold_minutes: ABSENT (too late)
                                        if minutes_late > settings.late_threshold_minutes:
                                            status = 'ABSENT'  # Too late, marked as absent
                                        elif minutes_late > settings.grace_period_minutes:
                                            status = 'LATE'  # Late but within acceptable threshold
                                        else:
                                            status = 'PRESENT'  # On time or within grace period

                                        # Check if this should be a time-out or time-in update
                                        should_do_timeout = False
                                        if not created and existing_attendance.time_out is None:
                                            # Student has an existing time-in without time_out
                                            # Check if this is a valid time-out attempt
                                            is_timeout_valid, timeout_error = validate_timeout_time(
                                                active_subject, today, scan_time, schedule, settings
                                            )

                                            if is_timeout_valid:
                                                should_do_timeout = True

                                        if should_do_timeout:
                                            # Valid time-out - student is checking out
                                            # Only update if time_out is not already set or if new time is different
                                            if existing_attendance.time_out is None or existing_attendance.time_out != stored_time:
                                                existing_attendance.time_out = stored_time
                                                existing_attendance.save(update_fields=['time_out'])
                                                time_in_str = existing_attendance.time_in.strftime('%I:%M %p') if existing_attendance.time_in else 'N/A'
                                                time_out_str = existing_attendance.time_out.strftime('%I:%M %p')
                                                messages.success(request, f"✓ Time Out! {student.name} - Time In: {time_in_str}, Time Out: {time_out_str}")

                                                # Send email notification for check-out
                                                send_attendance_confirmation_email(
                                                    student=student,
                                                    subject=active_subject,
                                                    attendance_date=today,
                                                    time_in=existing_attendance.time_in,
                                                    time_out=existing_attendance.time_out,
                                                    status=existing_attendance.status
                                                )
                                            else:
                                                # Time-out already recorded at this time - no duplicate
                                                time_in_str = existing_attendance.time_in.strftime('%I:%M %p') if existing_attendance.time_in else 'N/A'
                                                time_out_str = existing_attendance.time_out.strftime('%I:%M %p') if existing_attendance.time_out else 'N/A'
                                                messages.info(request, f"ℹ Time-out already recorded at {time_out_str}. No duplicate created.")
                                        else:
                                            # Student is checking in (time in) or updating existing record
                                            # Only update if time_in is not set or if new time is different
                                            if existing_attendance.time_in is None or existing_attendance.time_in != stored_time:
                                                existing_attendance.time = stored_time  # Keep for backward compatibility
                                                existing_attendance.time_in = stored_time
                                                existing_attendance.status = status
                                                existing_attendance.save(update_fields=['time', 'time_in', 'status'])
                                                messages.success(request, f"✓ Time In! {student.name} - {status} at {stored_time.strftime('%I:%M %p')}")

                                                # Send email notification for check-in
                                                send_attendance_confirmation_email(
                                                    student=student,
                                                    subject=active_subject,
                                                    attendance_date=today,
                                                    time_in=stored_time,
                                                    time_out=None,
                                                    status=status
                                                )

                                                # Check and send warning email if student has reached absence threshold
                                                if status == 'ABSENT':
                                                    check_and_send_warning_email(student, active_subject)
                                            else:
                                                # Time-in already recorded at this time - no duplicate
                                                time_in_str = existing_attendance.time_in.strftime('%I:%M %p') if existing_attendance.time_in else 'N/A'
                                                messages.info(request, f"ℹ Time-in already recorded at {time_in_str}. No duplicate created.")
                else:
                    messages.error(request, "No active subject found.")
            except Student.DoesNotExist:
                messages.error(request, "✗ Student not found")
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
    
    return render(request, 'attendance/mobile_scan.html', context)

# Student View (Public)
def student_view(request):
    student = None
    attendances = Attendance.objects.none()
    stats = {
        'total_present': 0,
        'total_absent': 0,
        'total_late': 0,
        'total_records': 0,
        'attendance_rate': 0.0
    }
    
    if request.method == 'POST':
        rfid_id = request.POST.get('rfid_id', '').strip()
        
        if not rfid_id:
            messages.error(request, "Please enter your RFID ID.")
        else:
            try:
                student = Student.objects.get(rfid_id=rfid_id)
                attendances = Attendance.objects.filter(student=student).order_by('-date', '-time')
                
                stats['total_present'] = attendances.filter(status='PRESENT').count()
                stats['total_absent'] = attendances.filter(status='ABSENT').count()
                stats['total_late'] = attendances.filter(status='LATE').count()
                stats['total_records'] = attendances.count()
                
                if stats['total_records'] > 0:
                    stats['attendance_rate'] = round((stats['total_present'] / stats['total_records']) * 100, 2)
                
            except Student.DoesNotExist:
                messages.error(request, "RFID ID not found.")
            except Exception as e:
                messages.error(request, f"An error occurred: {str(e)}")
    
    context = {
        'student': student,
        'attendances': attendances,
        'stats': stats,
    }
    return render(request, 'attendance/student_view.html', context)

# Student Login and Dashboard
def student_register(request):
    """Student registration view - allows students to create an account"""
    if request.user.is_authenticated:
        # Check if user is a student
        if hasattr(request.user, 'student_profile'):
            return redirect('student_dashboard')
        else:
            # If admin/staff, redirect to admin dashboard
            return redirect('dashboard')
    
    # Get active courses for the dropdown
    courses = Course.objects.filter(is_active=True).order_by('code')
    # Get all advisers for the dropdown
    advisers = Adviser.objects.all().order_by('name')
    # Get active sections for the dropdown
    sections = Section.objects.filter(is_active=True).order_by('code')
    
    if request.method == 'POST':
        # Get form data
        rfid_id = request.POST.get('rfid_id', '').strip()
        student_id = request.POST.get('student_id', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        middle_name = request.POST.get('middle_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()  # Normalize email to lowercase
        birthday = request.POST.get('birthday', '').strip()  # Get birthday field
        course_id = request.POST.get('course', '').strip()
        section_id = request.POST.get('section', '').strip()
        year = request.POST.get('year', '1').strip()
        adviser_id = request.POST.get('adviser', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        
        # Combine name parts and convert to uppercase
        name_parts = [part for part in [first_name, middle_name, last_name] if part]
        name = ' '.join(name_parts).upper() if name_parts else ''
        
        # Validation
        errors = []
        
        if not rfid_id:
            errors.append("RFID ID is required.")
        elif Student.objects.filter(rfid_id=rfid_id).exists():
            errors.append("This RFID ID is already registered.")
        
        if student_id and Student.objects.filter(student_id=student_id).exists():
            errors.append("This Student ID is already registered.")
        
        if not first_name:
            errors.append("First name is required.")
        
        if not last_name:
            errors.append("Last name is required.")
        
        if not email:
            errors.append("Email is required.")
        else:
            # Check if email exists in User table (case-insensitive)
            existing_user = User.objects.filter(email__iexact=email).first()
            if existing_user:
                # Check if this user is already linked to a student
                if hasattr(existing_user, 'student_profile'):
                    errors.append("This email is already registered.")
                # If user exists but has no student_profile, allow registration
                # (might be an orphaned user from a failed registration)
            
            # Check if email exists in Student table (case-insensitive)
            if Student.objects.filter(email__iexact=email).exists():
                errors.append("This email is already registered.")

        # Validate birthday
        if not birthday:
            errors.append("Date of birth is required.")

        # Validate and get course object
        course_obj = None
        if not course_id:
            errors.append("Course is required.")
        else:
            try:
                course_obj = Course.objects.get(id=course_id, is_active=True)
            except Course.DoesNotExist:
                errors.append("Please select a valid course.")
        
        # Validate and get section object (required)
        section_obj = None
        if not section_id:
            errors.append("Section is required.")
        else:
            try:
                section_obj = Section.objects.get(id=int(section_id), is_active=True)
            except (Section.DoesNotExist, ValueError):
                errors.append("Please select a valid section.")
        
        # Validate and get adviser object (optional)
        adviser_obj = None
        if adviser_id:
            try:
                adviser_obj = Adviser.objects.get(id=int(adviser_id))
            except (Adviser.DoesNotExist, ValueError):
                errors.append("Please select a valid adviser.")
        
        if not password:
            errors.append("Password is required.")
        elif len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        
        if password != password_confirm:
            errors.append("Passwords do not match.")
        
        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            try:
                # Use database transaction to ensure all data is saved atomically
                with transaction.atomic():
                    # Check if User already exists with this email (case-insensitive)
                    existing_user = User.objects.filter(email__iexact=email).first()
                    
                    if existing_user and not hasattr(existing_user, 'student_profile'):
                        # Reuse existing user (from a failed registration attempt)
                        user = existing_user
                        user.set_password(password)  # Update password
                        user.first_name = first_name.upper()
                        user.last_name = last_name.upper()
                        user.email = email  # Email is already normalized
                        user.save()
                    else:
                        # Create new User account
                        username = email  # Use email as username (already normalized)
                        if User.objects.filter(username=username).exists():
                            # If username exists, append a number
                            counter = 1
                            while User.objects.filter(username=f"{username}{counter}").exists():
                                counter += 1
                            username = f"{username}{counter}"
                        
                        user = User.objects.create_user(
                            username=username,
                            email=email,  # Email is already normalized
                            password=password,
                            first_name=first_name.upper(),
                            last_name=last_name.upper()
                        )
                    
                    # Create Student record with all form fields
                    student = Student.objects.create(
                        rfid_id=rfid_id,
                        student_id=student_id if student_id else None,  # Save student_id if provided
                        name=name,
                        email=email,  # Email is already normalized
                        birthday=birthday,  # Birthday is required and validated
                        course=course_obj,
                        section=section_obj,  # Section is required
                        year=year,
                        adviser=adviser_obj,  # Save adviser if provided
                        user=user
                    )
                
                # All data saved successfully
                # Send registration confirmation email
                try:
                    email_subject = "Registration Successful - Attendance RFID Monitoring System"
                    masked_email = mask_email(student.email)
                    email_body = f"""Dear {student.name},

Congratulations! You have successfully registered in the Attendance RFID Monitoring System.

Your registration details:
- Name: {student.name}
- Email: {masked_email}
- RFID ID: {student.rfid_id}
- Student ID: {student.student_id if student.student_id else 'Not provided'}
- Course: {student.course.name if student.course else 'Not assigned'}
- Section: {student.section.name if student.section else 'Not assigned'}
- Adviser: {student.adviser.name if student.adviser else 'Not assigned'}

You can now log in to the system using your RFID ID to track your attendance.

Thank you for registering!

Best regards,
Attendance RFID Monitoring System"""
                    
                    send_attendance_email(
                        student=student,
                        email_to=student.email,  # Use student.email instead of email variable
                        subject=email_subject,
                        message_body=email_body,
                        email_type='CUSTOM',
                        silent=False
                    )
                    messages.success(request, f"Registration successful! A confirmation email has been sent to {masked_email}. You can now login with your RFID ID.")
                except Exception as email_error:
                    # Log email error but don't fail registration
                    logger.error(f"Failed to send registration email to {student.email}: {str(email_error)}")
                    messages.success(request, "Registration successful! However, the confirmation email could not be sent. You can now login with your RFID ID.")
                
                return redirect('student_login')
                
            except Exception as e:
                # Transaction will automatically rollback on exception
                messages.error(request, f"An error occurred during registration: {str(e)}")
                print(f"Registration error: {traceback.format_exc()}")  # Log for debugging
    
    return render(request, 'attendance/student_register.html', {'courses': courses, 'advisers': advisers, 'sections': sections})

def student_login(request):
    """Student login view - students login with RFID ID only"""
    
    if request.user.is_authenticated:
        # Check if user is a student
        if hasattr(request.user, 'student_profile'):
            return redirect('student_history')
        else:
            # If admin/staff, redirect to admin dashboard
            return redirect('dashboard')
    
    if request.method == 'POST':
        rfid_id = request.POST.get('rfid_id', '').strip()
        
        if not rfid_id:
            messages.error(request, "Please enter your RFID ID.")
        else:
            try:
                # Find student by RFID ID
                student = Student.objects.get(rfid_id=rfid_id)
                
                # Check if student has a linked user account
                if student.user:
                    # Log in the student using their linked user account
                    user = student.user
                    
                    # SINGLE SIGN-ON ENFORCEMENT:
                    # Invalidate all previous sessions for this user
                    invalidate_previous_sessions(user)
                    
                    # Log in the user
                    login(request, user)
                    
                    # Create new session tracking record
                    create_user_session(request, user)
                    
                    messages.success(request, f"Welcome, {student.name}!")
                    return redirect('student_history')
                else:
                    # Automatically create a user account for the student
                    try:
                        # Generate username from student_id or rfid_id
                        username = student.student_id or student.rfid_id
                        if not username:
                            messages.error(request, "Student account cannot be created. Please contact your administrator.")
                            return render(request, 'attendance/student_login.html')
                        
                        # Check if username already exists
                        if User.objects.filter(username=username).exists():
                            # Try with email prefix
                            username = student.email.split('@')[0]
                            if User.objects.filter(username=username).exists():
                                # Try with rfid_id prefix
                                username = f"student_{student.rfid_id}"
                        
                        # Create user with unusable password (since login is via RFID only)
                        # Use a temporary password first, then set it to unusable
                        user = User.objects.create_user(
                            username=username,
                            email=student.email,
                            password='temp_password_123',  # Temporary password, will be set to unusable
                            first_name=student.name.split()[0] if student.name.split() else '',
                            last_name=' '.join(student.name.split()[1:]) if len(student.name.split()) > 1 else '',
                        )
                        user.set_unusable_password()  # Set unusable password since login is via RFID
                        user.save()
                        
                        # Link student to user
                        student.user = user
                        student.save()
                        
                        # SINGLE SIGN-ON ENFORCEMENT:
                        # Invalidate all previous sessions for this user
                        invalidate_previous_sessions(user)
                        
                        # Log in the student
                        login(request, user)
                        
                        # Create new session tracking record
                        create_user_session(request, user)
                        
                        messages.success(request, f"Welcome, {student.name}!")
                        return redirect('student_history')
                    except Exception as e:
                        messages.error(request, f"Error creating account: {str(e)}. Please contact your administrator.")
            except Student.DoesNotExist:
                messages.error(request, "RFID ID not found. Please check your RFID ID and try again.")
            except Exception as e:
                messages.error(request, f"An error occurred: {str(e)}")
    
    return render(request, 'attendance/student_login.html')

@login_required
def student_dashboard(request):
    """Student dashboard showing their absences and attendance"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Get system settings for default academic year
    settings_obj = get_cached_settings()
    academic_year_default = settings_obj.current_academic_year or '2025-2026'
    
    # Determine semester default based on current date
    try:
        start = settings_obj.semester_start_date
        end = settings_obj.semester_end_date
        today_date = timezone.now().date()
        midpoint = start + (end - start) / 2
        semester_default = '1st Semester' if today_date <= midpoint else '2nd Semester'
    except Exception:
        semester_default = '1st Semester'
    
    # Get filter parameters
    subject_id = request.GET.get('subject_id', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    time_filter = request.GET.get('time_filter', '')  # new, yesterday, past_week
    academic_year = request.GET.get('academic_year', academic_year_default)
    semester = request.GET.get('semester', semester_default)
    
    # Calculate date ranges for time filters
    today = timezone.localtime().date()
    yesterday = today - timedelta(days=1)
    past_week_start = today - timedelta(days=7)
    
    # Get all attendances for this student
    # Don't pass request to avoid month/year navigation interfering with academic year filtering
    attendances = Attendance.objects.filter(
        student=student,
        academic_year=academic_year,
        is_archived=False
    ).select_related('subject')
    
    # Filter by subject if provided
    if subject_id:
        try:
            attendances = attendances.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    # Filter by date range if provided
    if date_from:
        try:
            attendances = attendances.filter(date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
        except:
            pass
    
    if date_to:
        try:
            attendances = attendances.filter(date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
        except:
            pass
    
    # Get absences specifically
    absences = attendances.filter(status='ABSENT')
    
    # Get subjects for this student
    student_subjects = StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).select_related('subject')
    
    # Calculate statistics
    total_attendances = attendances.count()
    total_present = attendances.filter(status='PRESENT').count()
    total_absent = attendances.filter(status='ABSENT').count()
    total_late = attendances.filter(status='LATE').count()
    
    attendance_rate = 0.0
    if total_attendances > 0:
        attendance_rate = round((total_present / total_attendances) * 100, 2)
    
    # Get subject-wise statistics
    subject_stats = []
    for ss in student_subjects:
        subject_attendances = attendances.filter(subject=ss.subject)
        subject_total = subject_attendances.count()
        subject_present = subject_attendances.filter(status='PRESENT').count()
        subject_absent = subject_attendances.filter(status='ABSENT').count()
        subject_late = subject_attendances.filter(status='LATE').count()
        subject_rate = round((subject_present / subject_total * 100) if subject_total > 0 else 0, 2)
        
        subject_stats.append({
            'subject': ss.subject,
            'total': subject_total,
            'present': subject_present,
            'absent': subject_absent,
            'late': subject_late,
            'rate': subject_rate,
        })
    
    # Paginate absences
    paginator = Paginator(absences, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get recent attendance records with time in/out (for display)
    # Use the same filtered attendances but exclude absences and limit to 50 most recent
    # Order by date (most recent first), then by time fields
    recent_attendances_qs = attendances.exclude(status='ABSENT').order_by(
        '-date', 
        '-time_out', 
        '-time_in', 
        '-time'
    )[:50]
    
    # Create time-filtered attendance lists for tabs
    # Today's records (New)
    today_attendances_qs = attendances.exclude(status='ABSENT').filter(date=today).order_by(
        '-time_out', '-time_in', '-time'
    )
    
    # Yesterday's records
    yesterday_attendances_qs = attendances.exclude(status='ABSENT').filter(date=yesterday).order_by(
        '-time_out', '-time_in', '-time'
    )
    
    # Past week records (last 7 days, excluding today)
    past_week_attendances_qs = attendances.exclude(status='ABSENT').filter(
        date__gte=past_week_start,
        date__lt=today
    ).order_by('-date', '-time_out', '-time_in', '-time')
    
    # Helper function to format attendance records
    def format_attendance_records(qs):
        records = []
        for att in qs:
            time_in_str = None
            if att.time_in:
                time_in_str = att.time_in.strftime('%I:%M %p')
            elif att.time:
                time_in_str = att.time.strftime('%I:%M %p')
            
            time_out_str = None
            if att.time_out:
                time_out_str = att.time_out.strftime('%I:%M %p')
            
            records.append({
                'attendance': att,
                'time_in_formatted': time_in_str,
                'time_out_formatted': time_out_str,
            })
        return records
    
    # Format all attendance records
    recent_attendances = format_attendance_records(recent_attendances_qs)
    today_attendances = format_attendance_records(today_attendances_qs)
    yesterday_attendances = format_attendance_records(yesterday_attendances_qs)
    past_week_attendances = format_attendance_records(past_week_attendances_qs)
    
    # Get counts for tab badges
    today_count = today_attendances_qs.count()
    yesterday_count = yesterday_attendances_qs.count()
    past_week_count = past_week_attendances_qs.count()
    
    # Convert subject_id to int for template comparison
    selected_subject_id_int = None
    if subject_id:
        try:
            selected_subject_id_int = int(subject_id)
        except (ValueError, TypeError):
            pass
    
    # Get calendar events (holidays and no-class days) for the current month
    from datetime import date
    import calendar as cal
    
    # Get current month or month from request
    month = request.GET.get('month')
    year = request.GET.get('year')
    
    if month and year:
        try:
            current_month = int(month)
            current_year = int(year)
        except (ValueError, TypeError):
            current_month = today.month
            current_year = today.year
    else:
        current_month = today.month
        current_year = today.year
    
    # Calculate previous and next month/year
    if current_month == 1:
        prev_month = 12
        prev_year = current_year - 1
    else:
        prev_month = current_month - 1
        prev_year = current_year
    
    if current_month == 12:
        next_month = 1
        next_year = current_year + 1
    else:
        next_month = current_month + 1
        next_year = current_year
    
    # Get first and last day of the month
    first_day = date(current_year, current_month, 1)
    last_day = date(current_year, current_month, cal.monthrange(current_year, current_month)[1])
    
    # Get calendar events for this month, filtered by student's section
    calendar_events = CalendarEvent.objects.filter(
        date__gte=first_day,
        date__lte=last_day
    )
    # Filter by student's section (show events for their section OR global events)
    if student.section:
        calendar_events = calendar_events.filter(
            Q(section=student.section) | Q(section__isnull=True)
        )
    calendar_events = calendar_events.order_by('date')
    
    # Generate year range for dropdown (current year ± 5 years)
    year_range = list(range(current_year - 5, current_year + 6))
    
    # Prepare calendar data for template
    calendar_data = []
    for event in calendar_events:
        calendar_data.append({
            'date': event.date.isoformat(),
            'title': event.title,
            'event_type': event.event_type,
            'description': event.description,
            'start_time': event.start_time.strftime('%I:%M %p') if event.start_time else None,
            'end_time': event.end_time.strftime('%I:%M %p') if event.end_time else None,
        })
    
    context = {
        'student': student,
        'absences': page_obj,
        'recent_attendances': recent_attendances,
        'today_attendances': today_attendances,
        'yesterday_attendances': yesterday_attendances,
        'past_week_attendances': past_week_attendances,
        'today_count': today_count,
        'yesterday_count': yesterday_count,
        'past_week_count': past_week_count,
        'today_date': today,
        'yesterday_date': yesterday,
        'past_week_start': past_week_start,
        'total_attendances': total_attendances,
        'total_present': total_present,
        'total_absent': total_absent,
        'total_late': total_late,
        'attendance_rate': attendance_rate,
        'subject_stats': subject_stats,
        'subjects': [ss.subject for ss in student_subjects],
        'selected_subject_id': subject_id,
        'selected_subject_id_int': selected_subject_id_int,
        'date_from': date_from,
        'date_to': date_to,
        'time_filter': time_filter,
        'academic_year': academic_year,
        'semester': semester,
        'calendar_events': json.dumps(calendar_data),
        'current_month': current_month,
        'current_year': current_year,
        'month_name': cal.month_name[current_month],
        'prev_month': prev_month,
        'prev_year': prev_year,
        'next_month': next_month,
        'next_year': next_year,
        'year_range': year_range,
        'birthday_message_count': BirthdayMessage.objects.filter(to_student=student).count(),
    }
    return render(request, 'attendance/student_dashboard.html', context)

@login_required
def student_absences(request):
    """Student view showing only absences and allowing justification submission."""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Get system settings for default academic year
    settings_obj = get_cached_settings()
    academic_year_default = settings_obj.current_academic_year or '2025-2026'
    
    # Determine semester default based on current date
    try:
        start = settings_obj.semester_start_date
        end = settings_obj.semester_end_date
        today_date = timezone.now().date()
        midpoint = start + (end - start) / 2
        semester_default = '1st Semester' if today_date <= midpoint else '2nd Semester'
    except Exception:
        semester_default = '1st Semester'

    if request.method == 'POST':
        absence_id = request.POST.get('absence_id')
        reason = request.POST.get('reason', '').strip()
        evidence_files = request.FILES.getlist('evidence')

        if not absence_id:
            messages.error(request, "Invalid request. Absence ID is missing.")
            return redirect('student_absences')

        try:
            # Get the absence record and ensure it belongs to the logged-in student
            absence = Attendance.objects.get(id=int(absence_id), student=student, status='ABSENT')

            if reason:
                absence.reason = reason

            # Handle multiple evidence files with validation and duplicate prevention
            if evidence_files:
                uploaded_count = 0
                skipped_count = 0
                error_count = 0
                allowed_extensions = ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'heic', 'webp']
                max_file_size = 10 * 1024 * 1024  # 10MB limit
                
                # Get existing file hashes to prevent duplicates
                import hashlib
                existing_evidences = absence.evidences.all()
                existing_hashes = set()
                
                for existing in existing_evidences:
                    try:
                        existing.file.seek(0)
                        file_hash = hashlib.md5(existing.file.read()).hexdigest()
                        existing_hashes.add(file_hash)
                    except Exception:
                        pass
                
                for evidence_file in evidence_files:
                    # Validate file extension
                    file_ext = evidence_file.name.split('.')[-1].lower()
                    if file_ext not in allowed_extensions:
                        error_count += 1
                        messages.warning(request, f"File '{evidence_file.name}' has an unsupported format. Allowed: {', '.join(allowed_extensions)}")
                        continue
                    
                    # Validate file size
                    if evidence_file.size > max_file_size:
                        error_count += 1
                        messages.warning(request, f"File '{evidence_file.name}' is too large. Maximum size is 10MB.")
                        continue
                    
                    # Check for duplicates using file hash
                    try:
                        evidence_file.seek(0)
                        file_hash = hashlib.md5(evidence_file.read()).hexdigest()
                        evidence_file.seek(0)  # Reset file pointer
                        
                        if file_hash in existing_hashes:
                            skipped_count += 1
                            continue
                        
                        # Create the evidence record
                        AbsenceEvidence.objects.create(
                            attendance=absence,
                            file=evidence_file
                        )
                        existing_hashes.add(file_hash)
                        uploaded_count += 1
                    except Exception as e:
                        error_count += 1
                        messages.error(request, f"Error uploading '{evidence_file.name}': {str(e)}")
                
                # Provide feedback on upload results
                if uploaded_count > 0:
                    messages.success(request, f"Successfully uploaded {uploaded_count} file{'s' if uploaded_count > 1 else ''}.")
                if skipped_count > 0:
                    messages.info(request, f"{skipped_count} duplicate file{'s' if skipped_count > 1 else ''} skipped.")

            if reason or (evidence_files and uploaded_count > 0):
                absence.save()
                if not evidence_files:
                    messages.success(request, "Your absence justification has been submitted successfully.")
            else:
                if not reason and not evidence_files:
                    messages.warning(request, "Please provide a reason or upload an evidence file.")

        except (Attendance.DoesNotExist, ValueError):
            messages.error(request, "Invalid absence record.")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
        
        # Redirect back to the same page, preserving filters
        query_params = request.GET.urlencode()
        return redirect(f"{reverse('student_absences')}?{query_params}")

    # Filters
    subject_id = request.GET.get('subject_id', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    academic_year = request.GET.get('academic_year', academic_year_default)
    semester = request.GET.get('semester', semester_default)

    # Base queryset for absences
    absences_qs = filter_current_year_attendance(Attendance.objects.filter(student=student, status='ABSENT').select_related('subject'), request)

    # Apply filters
    if subject_id:
        try:
            absences_qs = absences_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass

    if date_from:
        try:
            absences_qs = absences_qs.filter(date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
        except Exception:
            pass

    if date_to:
        try:
            absences_qs = absences_qs.filter(date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
        except Exception:
            pass

    # Pagination
    paginator = Paginator(absences_qs.order_by('-date', '-time'), 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Subjects for filter dropdown
    student_subjects = StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).select_related('subject')

    context = {
        'student': student,
        'absences': page_obj,
        'subjects': [ss.subject for ss in student_subjects],
        'academic_year': academic_year,
        'semester': semester,
        'selected_subject_id': subject_id,
        'date_from': date_from,
        'date_to': date_to,
    }
    return render(request, 'attendance/student_absences.html', context)

@login_required
def student_justify_absence(request, attendance_id):
    """Handle justification submission for a specific absence."""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        return redirect('student_login')
    
    if request.method != 'POST':
        messages.error(request, "Invalid request method.")
        return redirect('student_absences')
    
    try:
        # Get the absence record and ensure it belongs to the logged-in student
        absence = Attendance.objects.get(id=attendance_id, student=student, status='ABSENT')
        
        reason = request.POST.get('reason', '').strip()
        evidence_files = request.FILES.getlist('evidences')
        
        if not reason and not evidence_files:
            messages.warning(request, "Please provide a reason or upload evidence files.")
            return redirect('student_absences')
        
        # Update the reason
        if reason:
            absence.reason = reason
            absence.save()
        
        # Handle evidence files
        if evidence_files:
            uploaded_count = 0
            skipped_count = 0
            error_count = 0
            allowed_extensions = ['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx', 'heic', 'webp', 'gif']
            max_file_size = 10 * 1024 * 1024  # 10MB limit
            
            # Get existing file hashes to prevent duplicates
            import hashlib
            existing_evidences = absence.evidences.all()
            existing_hashes = set()
            
            for existing in existing_evidences:
                try:
                    existing.file.seek(0)
                    file_hash = hashlib.md5(existing.file.read()).hexdigest()
                    existing_hashes.add(file_hash)
                except Exception:
                    pass
            
            for evidence_file in evidence_files:
                # Validate file extension
                file_ext = evidence_file.name.split('.')[-1].lower()
                if file_ext not in allowed_extensions:
                    error_count += 1
                    messages.warning(request, f"File '{evidence_file.name}' has an unsupported format. Allowed: {', '.join(allowed_extensions)}")
                    continue
                
                # Validate file size
                if evidence_file.size > max_file_size:
                    error_count += 1
                    messages.warning(request, f"File '{evidence_file.name}' is too large. Maximum size is 10MB.")
                    continue
                
                # Check for duplicates using file hash
                try:
                    evidence_file.seek(0)
                    file_hash = hashlib.md5(evidence_file.read()).hexdigest()
                    evidence_file.seek(0)  # Reset file pointer
                    
                    if file_hash in existing_hashes:
                        skipped_count += 1
                        continue
                    
                    # Create the evidence record
                    AbsenceEvidence.objects.create(
                        attendance=absence,
                        file=evidence_file
                    )
                    existing_hashes.add(file_hash)
                    uploaded_count += 1
                except Exception as e:
                    error_count += 1
                    messages.error(request, f"Error uploading '{evidence_file.name}': {str(e)}")
            
            # Provide feedback on upload results
            if uploaded_count > 0:
                messages.success(request, f"Successfully uploaded {uploaded_count} evidence file{'s' if uploaded_count > 1 else ''}.")
            if skipped_count > 0:
                messages.info(request, f"{skipped_count} duplicate file{'s' if skipped_count > 1 else ''} skipped.")
        
        if reason or (evidence_files and uploaded_count > 0):
            messages.success(request, "Your absence justification has been submitted successfully!")
        
    except Attendance.DoesNotExist:
        messages.error(request, "Absence record not found or you don't have permission to justify it.")
    except Exception as e:
        messages.error(request, f"An error occurred: {str(e)}")
    
    return redirect('student_absences')

@login_required
def student_enroll_subjects(request):
    """Student view to enroll/unenroll in subjects"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Get system settings to determine default academic year and semester
    settings_obj = get_cached_settings()
    academic_year_default = settings_obj.current_academic_year or '2025-2026'
    
    # Determine semester default based on current date
    try:
        start = settings_obj.semester_start_date
        end = settings_obj.semester_end_date
        today_date = timezone.now().date()
        midpoint = start + (end - start) / 2
        semester_default = '1st Semester' if today_date <= midpoint else '2nd Semester'
    except Exception:
        semester_default = '1st Semester'
    
    academic_year = request.GET.get('academic_year', academic_year_default)
    semester = request.GET.get('semester', semester_default)
    
    if request.method == 'POST':
        academic_year = request.POST.get('academic_year', academic_year)
        semester = request.POST.get('semester', semester)
        action = request.POST.get('action')
        subject_id = request.POST.get('subject_id')

        if action == 'cancel_request':
            try:
                subject_id_int = int(subject_id)
            except (TypeError, ValueError):
                messages.error(request, "Invalid subject selected.")
            else:
                enrollment_request = EnrollmentRequest.objects.filter(
                    student=student,
                    subject_id=subject_id_int,
                    academic_year=academic_year,
                    semester=semester,
                    status='PENDING'
                ).select_related('subject').first()

                if enrollment_request:
                    subject = enrollment_request.subject
                    enrollment_request.delete()
                    messages.success(
                        request,
                        f"Enrollment request for {subject.code} - {subject.name} has been cancelled."
                    )
                else:
                    messages.warning(request, "No pending enrollment request found for the selected subject.")
        else:
            try:
                subject = Subject.objects.get(id=subject_id, is_active=True)
                
                if action == 'enroll':
                    # Check if already enrolled
                    existing_enrollment = StudentSubject.objects.filter(
                        student=student,
                        subject=subject,
                        academic_year=academic_year,
                        semester=semester,
                    ).exists()
                    
                    if existing_enrollment:
                        messages.info(request, f"You are already enrolled in {subject.code} - {subject.name}.")
                    else:
                        # Check if there's already a pending request
                        pending_request = EnrollmentRequest.objects.filter(
                            student=student,
                            subject=subject,
                            academic_year=academic_year,
                            semester=semester,
                            status='PENDING'
                        ).exists()
                        
                        if pending_request:
                            messages.info(request, f"You already have a pending enrollment request for {subject.code} - {subject.name}. Please wait for your adviser's approval.")
                        else:
                            # Create enrollment request (pending adviser approval)
                            EnrollmentRequest.objects.create(
                                student=student,
                                subject=subject,
                                academic_year=academic_year,
                                semester=semester,
                                status='PENDING'
                            )
                            messages.success(request, f"Enrollment request submitted for {subject.code} - {subject.name}! Your adviser will review and confirm your enrollment.")
            
                elif action == 'unenroll':
                    # Unenroll student from subject (no confirmation needed for unenrollment)
                    deleted = StudentSubject.objects.filter(
                        student=student,
                        subject=subject,
                        academic_year=academic_year,
                        semester=semester,
                    ).delete()
                    if deleted[0] > 0:
                        messages.success(request, f"Successfully unenrolled from {subject.code} - {subject.name}!")
                    else:
                        messages.warning(request, f"You are not enrolled in {subject.code} - {subject.name}.")

                # For any other action, fall through silently

            except Subject.DoesNotExist:
                messages.error(request, "Subject not found or is not active.")
            except Exception as e:
                messages.error(request, f"An error occurred: {str(e)}")
        
        # Redirect back to the same page with preserved parameters
        from urllib.parse import urlencode
        params = {'academic_year': academic_year, 'semester': semester}
        return redirect(f"{reverse('student_enroll_subjects')}?{urlencode(params)}")
    
    # Get all active subjects for the selected semester with prefetched schedules
    # Filter by student's section - ONLY show subjects assigned to their specific section
    all_subjects = Subject.objects.filter(is_active=True, semester=semester).select_related('adviser', 'instructor').prefetch_related('schedules')
    
    # Check if student is regular or irregular
    if not student.is_regular:
        # Irregular students can see ALL subjects for the semester, regardless of section
        all_subjects = all_subjects.distinct().order_by('code')
    else:
        # Regular students: Filter subjects by student's section - strict matching
        if student.section:
            # ONLY show subjects that have the student's section assigned
            all_subjects = all_subjects.filter(sections=student.section).distinct()
        else:
            # If student has no section assigned, they cannot see any subjects
            all_subjects = Subject.objects.none()
        
        all_subjects = all_subjects.order_by('code')
    
    # Get enrolled subject IDs for current academic year and semester
    enrolled_subject_ids = list(StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).values_list('subject_id', flat=True))
    
    # Get pending request subject IDs
    pending_subject_ids = list(EnrollmentRequest.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester,
        status='PENDING'
    ).values_list('subject_id', flat=True))
    
    # Prepare subject data separated by status
    enrolled_subjects = []
    pending_subjects = []
    available_subjects = []
    
    for subject in all_subjects:
        item = {'subject': subject}
        
        if subject.id in enrolled_subject_ids:
            enrolled_subjects.append(item)
        elif subject.id in pending_subject_ids:
            pending_subjects.append(item)
        else:
            available_subjects.append(item)
    
    # Legacy support - keep subjects_data for backward compatibility
    subjects_data = []
    for subject in all_subjects:
        is_enrolled = subject.id in enrolled_subject_ids
        is_pending = subject.id in pending_subject_ids
        subjects_data.append({
            'subject': subject,
            'is_enrolled': is_enrolled,
            'is_pending': is_pending,
        })
    
    context = {
        'student': student,
        'subjects_data': subjects_data,  # Legacy support
        'enrolled_subjects': enrolled_subjects,
        'pending_subjects': pending_subjects,
        'available_subjects': available_subjects,
        'academic_year': academic_year,
        'semester': semester,
        'enrolled_count': len(enrolled_subject_ids),
        'pending_count': len(pending_subject_ids),
        'available_count': len(available_subjects),
        'total_count': all_subjects.count(),
    }
    return render(request, 'attendance/student_enroll_subjects.html', context)

@login_required
def student_logout(request):
    """Student logout view"""
    logout(request)
    messages.info(request, "You have been logged out successfully.")
    return redirect('student_login')

@login_required
def student_features_view(request):
    """Student features dashboard showing all available features and statistics"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')

    # Get all attendances for this student
    attendances = filter_current_year_attendance(Attendance.objects.filter(student=student).select_related('subject').order_by('-date', '-time'), request)
    
    # Today's attendance statistics
    today = timezone.now().date()
    today_attendance = attendances.filter(date=today)
    present_today = today_attendance.filter(status='PRESENT').count()
    absent_today = today_attendance.filter(status='ABSENT').count()
    late_today = today_attendance.filter(status='LATE').count()
    
    # Overall statistics
    total_attendances = attendances.count()
    total_present = attendances.filter(status='PRESENT').count()
    persisted_absent = attendances.filter(status='ABSENT').count()
    total_late = attendances.filter(status='LATE').count()

    # Compute virtual absences based on schedules and system semester range
    settings_obj = get_cached_settings()
    start_date = settings_obj.semester_start_date
    end_date = settings_obj.semester_end_date

    # Persisted attendances within semester range
    attendances_semester = attendances.filter(date__gte=start_date, date__lte=end_date)
    existing_keys = set(attendances_semester.values_list('subject_id', 'date'))

    # Cap virtual absence generation to today only after the configured class end time
    # This prevents today's sessions from being counted as ABSENT until the day has ended
    manila_now = get_manila_now()
    today_date = manila_now.date()
    # If the semester end is before or equal to today, use semester end; otherwise
    # only include today if current Manila time is on/after settings.class_end_time
    if end_date <= today_date:
        effective_end_for_absences = end_date
    else:
        try:
            if manila_now.time() >= settings_obj.class_end_time:
                effective_end_for_absences = today_date
            else:
                effective_end_for_absences = today_date - timedelta(days=1)
        except Exception:
            # Fallback: if any error, don't include today
            effective_end_for_absences = today_date - timedelta(days=1)

    # Determine academic year and semester defaults from SystemSettings
    # Academic year default: use current_academic_year from settings
    # Semester default: split the semester range in half; dates on or before midpoint -> '1st Semester', otherwise '2nd Semester'
    start = settings_obj.semester_start_date
    end = settings_obj.semester_end_date
    
    # Use the current academic year from settings instead of calculating from dates
    academic_year_default = settings_obj.current_academic_year or '2025-2026'

    try:
        today_date = timezone.now().date()
        midpoint = start + (end - start) / 2
        semester_default = '1st Semester' if today_date <= midpoint else '2nd Semester'
    except Exception:
        semester_default = request.GET.get('semester', '1st Semester')

    academic_year = request.GET.get('academic_year', academic_year_default)
    semester = request.GET.get('semester', semester_default)

    # Enrolled subjects for this student in the selected academic year/semester
    student_subjects = StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).select_related('subject')

    total_virtual_absent = 0
    subject_virtual_map = {}
    for ss in student_subjects:
        subj = ss.subject
        virtual_count = 0

        # Specific date schedules
        date_scheds = SubjectSchedule.objects.filter(subject=subj, date__isnull=False)
        for ds in date_scheds:
            sess_date = ds.date
            # Only count scheduled dates up to today (effective_end_for_absences)
            if start_date <= sess_date <= effective_end_for_absences:
                key = (subj.id, sess_date)
                if key not in existing_keys:
                    virtual_count += 1

        # Weekly schedules
        weekly_scheds = SubjectSchedule.objects.filter(subject=subj, date__isnull=True)
        day_map = set([s.day_of_week for s in weekly_scheds if s.day_of_week is not None])
        if day_map:
            current = start_date
            # Only iterate up to effective_end_for_absences to avoid future dates
            while current <= effective_end_for_absences:
                if current.weekday() in day_map:
                    key = (subj.id, current)
                    if key not in existing_keys:
                        virtual_count += 1
                current += timedelta(days=1)

        subject_virtual_map[subj.id] = virtual_count
        total_virtual_absent += virtual_count

    # Final totals include persisted absents + virtual absents
    total_absent = persisted_absent + total_virtual_absent

    # Compute attendance rate. Treat LATE as attended for rate calculations.
    attended_count = total_present + total_late
    total_expected = attended_count + total_absent
    attendance_rate = 0.0
    if total_expected > 0:
        attendance_rate = round((attended_count / total_expected) * 100, 2)
    
    # (student_subjects already initialized above using SystemSettings defaults)
    
    # Get pending enrollment requests
    pending_enrollments = EnrollmentRequest.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester,
        status='PENDING'
    ).count()
    
    # Recent attendance (last 10)
    recent_attendance = attendances.select_related('subject').order_by('-date', '-time_in', '-time')[:10]
    
    # Subject-wise statistics
    subject_stats = []
    for ss in student_subjects:
        subject_attendances = attendances.filter(subject=ss.subject)
        subject_present = subject_attendances.filter(status='PRESENT').count()
        subject_late = subject_attendances.filter(status='LATE').count()
        subject_absent_persisted = subject_attendances.filter(status='ABSENT').count()
        subject_virtual = subject_virtual_map.get(ss.subject.id, 0)

        # Total expected sessions for the subject (persisted + virtual absents)
        subject_total_expected = subject_present + subject_late + subject_absent_persisted + subject_virtual
        # Rate treats LATE as attended
        subject_attended = subject_present + subject_late
        subject_rate = round((subject_attended / subject_total_expected * 100) if subject_total_expected > 0 else 0, 2)
        
        # Today's stats for this subject
        subject_today = today_attendance.filter(subject=ss.subject)
        subject_present_today = subject_today.filter(status='PRESENT').count()
        subject_absent_today = subject_today.filter(status='ABSENT').count()
        subject_late_today = subject_today.filter(status='LATE').count()
        
        subject_stats.append({
            'subject': ss.subject,
            'total': subject_total_expected,
            'present': subject_present,
            'absent': subject_absent_persisted + subject_virtual,
            'late': subject_late,
            'rate': subject_rate,
            'present_today': subject_present_today,
            'absent_today': subject_absent_today,
            'late_today': subject_late_today,
        })
    
    context = {
        'student': student,
        'total_attendances': total_attendances,
        'total_present': total_present,
        'total_absent': total_absent,
        'total_late': total_late,
        'attendance_rate': attendance_rate,
        'present_today': present_today,
        'absent_today': absent_today,
        'late_today': late_today,
        'pending_enrollments': pending_enrollments,
        'recent_attendance': recent_attendance,
        'subject_stats': subject_stats,
        'enrolled_subjects_count': student_subjects.count(),
        'academic_year': academic_year,
        'semester': semester,
    }
    return render(request, 'attendance/student_features.html', context)


@login_required
def dino_game(request):
    """
    Educational Dinosaur Run mini-game for students.
    Uses the student's enrolled subjects as selectable categories in the lobby.
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')

    # Determine academic year and semester similar to student_features_view
    settings_obj = get_cached_settings()
    start = settings_obj.semester_start_date
    end = settings_obj.semester_end_date

    # Use the current academic year from settings instead of calculating from dates
    academic_year_default = settings_obj.current_academic_year or '2025-2026'

    # Semester split midpoint
    try:
        today_date = timezone.now().date()
        midpoint = start + (end - start) / 2
        semester_default = '1st Semester' if today_date <= midpoint else '2nd Semester'
    except Exception:
        semester_default = request.GET.get('semester', '1st Semester')

    academic_year = request.GET.get('academic_year', academic_year_default)
    semester = request.GET.get('semester', semester_default)

    # Get only subjects the student is enrolled in
    enrolled_subject_ids = StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).values_list('subject_id', flat=True)
    
    # Get enrolled subjects that are active
    enrolled_subjects = Subject.objects.filter(
        id__in=enrolled_subject_ids,
        is_active=True
    ).order_by('code')

    # Build lightweight subject list for the lobby with quiz counts
    subject_categories = []
    for subject in enrolled_subjects:
        # Count available questions for this subject
        quiz_count = Question.objects.filter(
            subject=subject,
            is_active=True
        ).count()
        
        # Only include subjects with available quizzes
        if quiz_count > 0:
            subject_categories.append({
                'id': subject.id,
                'code': subject.code,
                'name': subject.name,
                'semester': subject.semester,
                'quiz_count': quiz_count,
            })

    # Get folders only for enrolled subjects
    folders = QuestionFolder.objects.filter(
        is_active=True,
        subject__is_active=True,
        subject_id__in=enrolled_subject_ids
    ).select_related('subject').order_by('subject__code', 'name')
    
    # Build folders data with attempts remaining
    folders_data = []
    for folder in folders:
        # Count quiz questions in this folder
        quiz_count = folder.questions.filter(is_active=True).count()
        
        # Calculate attempts remaining for this folder
        attempts_remaining = None
        if folder.max_attempts > 0:
            try:
                quiz_attempt = QuizAttempt.objects.get(
                    student=student,
                    folder=folder,
                    subject=folder.subject
                )
                attempts_remaining = max(0, folder.max_attempts - quiz_attempt.attempt_count)
            except QuizAttempt.DoesNotExist:
                attempts_remaining = folder.max_attempts
        
        folders_data.append({
            'id': folder.id,
            'name': folder.name,
            'subject_id': folder.subject.id,
            'subject_code': folder.subject.code,
            'description': folder.description,
            'timer_enabled': folder.timer_enabled,
            'time_limit_minutes': folder.time_limit_minutes,
            'show_answer_feedback': folder.show_answer_feedback,
            'enable_next_button': folder.enable_next_button,
            'max_attempts': folder.max_attempts,
            'attempts_remaining': attempts_remaining,
            'quiz_count': quiz_count,
        })

    # Get available question types from Question model with labels
    question_types = Question.QUESTION_TYPE_CHOICES
    
    context = {
        'student': student,
        'subject_categories': subject_categories,
        'folders': folders_data,
        'academic_year': academic_year,
        'semester': semester,
        'question_types': question_types,
    }
    return render(request, 'attendance/dino_game.html', context)

@login_required
def dino_game_questions_api(request):
    """API endpoint to fetch questions for the dinosaur game"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    subject_id = request.GET.get('subject_id')
    question_type = request.GET.get('question_type', '')
    difficulty = request.GET.get('difficulty', '')
    folder_id = request.GET.get('folder_id', '')
    
    if not subject_id:
        return JsonResponse({'error': 'subject_id is required'}, status=400)
    
    # Verify subject exists and is active (allow all subjects, not just enrolled ones)
    try:
        subject = Subject.objects.get(id=subject_id, is_active=True)
    except Subject.DoesNotExist:
        return JsonResponse({'error': 'Subject not found or not active'}, status=404)
    
    # Fetch questions
    questions_query = Question.objects.filter(
        subject_id=subject_id,
        is_active=True
    )
    
    # Apply difficulty filter only if specified
    if difficulty:
        questions_query = questions_query.filter(difficulty=difficulty)
    
    if question_type:
        questions_query = questions_query.filter(question_type=question_type)
    
    # Filter by folder if specified
    folder = None
    if folder_id:
        try:
            folder = QuestionFolder.objects.get(id=int(folder_id), is_active=True)
            questions_query = questions_query.filter(folder=folder)
            
            # Check if folder has max attempts limit
            if folder.max_attempts > 0:
                # Check QuizAttempt record for this student, folder, and subject
                try:
                    quiz_attempt = QuizAttempt.objects.get(
                        student=student,
                        folder=folder,
                        subject=subject
                    )
                    attempts_count = quiz_attempt.attempt_count
                except QuizAttempt.DoesNotExist:
                    attempts_count = 0
                
                if attempts_count >= folder.max_attempts:
                    return JsonResponse({
                        'error': f'You have reached the maximum number of attempts ({folder.max_attempts}) for this quiz.',
                        'max_attempts_reached': True,
                        'attempts_used': attempts_count,
                        'max_attempts': folder.max_attempts,
                        'highest_score': quiz_attempt.highest_score if 'quiz_attempt' in locals() else 0,
                        'best_accuracy': round((quiz_attempt.correct_answers / quiz_attempt.total_questions_answered * 100) if quiz_attempt.total_questions_answered > 0 else 0, 1) if 'quiz_attempt' in locals() else 0,
                        'questions': [],
                        'count': 0,
                    }, status=403)
        except (ValueError, QuestionFolder.DoesNotExist):
            pass
    
    # Get all questions and randomize them (no duplicates)
    questions = list(questions_query.order_by('?'))
    
    # Get folder settings or use defaults
    timer_enabled = folder.timer_enabled if folder else True
    time_limit_minutes = folder.time_limit_minutes if folder else 30
    show_answer_feedback = folder.show_answer_feedback if folder else False
    enable_next_button = getattr(folder, 'enable_next_button', False) if folder else False
    
    if questions:
        # Convert to game format - each question appears only once
        questions_data = []
        for q in questions:
            question_dict = {
                'id': q.id,
                'subjectLabel': q.subject.code,
                'question': q.question_text,
                'options': q.get_options_list(),
            }
            # Add image URL if available
            if q.image:
                question_dict['image'] = q.image.url
            questions_data.append(question_dict)
        
        return JsonResponse({
            'questions': questions_data,
            'count': len(questions_data),
            'max_questions': len(questions_data),  # Tell frontend the actual max
            'timer_enabled': timer_enabled,
            'time_limit_minutes': time_limit_minutes,
            'show_answer_feedback': show_answer_feedback,
            'enable_next_button': enable_next_button,  # For manual navigation
        })
    else:
        # No questions available
        return JsonResponse({
            'error': 'No questions available for this subject',
            'questions': [],
            'count': 0,
            'max_questions': 0,
            'timer_enabled': timer_enabled,
            'time_limit_minutes': time_limit_minutes,
            'show_answer_feedback': show_answer_feedback,
            'enable_next_button': enable_next_button,
        }, status=404)


@csrf_exempt
@login_required
@require_http_methods(["POST"])
def dino_game_save_answer(request):
    """API endpoint to save student's answer to a question"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        question_id = data.get('question_id')
        is_correct = data.get('is_correct', False)
        game_score = data.get('game_score', 0)
        time_taken = data.get('time_taken', 0)
        
        if not question_id:
            return JsonResponse({'error': 'question_id is required'}, status=400)
        
        # Check if the question still exists and is active
        try:
            question = Question.objects.get(id=question_id, is_active=True)
        except Question.DoesNotExist:
            # Question was deleted or deactivated - skip saving but return success
            # to prevent frontend errors
            logger.warning(f"Question {question_id} not found or inactive - skipping save")
            return JsonResponse({
                'success': True, 
                'message': 'Question no longer available',
                'skipped': True
            })
        
        # Save the game session
        GameSession.objects.create(
            student=student,
            question=question,
            subject=question.subject,
            is_correct=is_correct,
            game_score=game_score,
            time_taken_seconds=time_taken
        )
        
        return JsonResponse({'success': True, 'message': 'Answer saved successfully'})
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error saving game answer: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to save answer'}, status=500)


@csrf_exempt
@login_required
@require_http_methods(["POST"])
def dino_game_batch_save_answers(request):
    """API endpoint to batch save multiple student answers at once"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        answers = data.get('answers', [])
        
        if not answers or not isinstance(answers, list):
            return JsonResponse({'error': 'answers list is required'}, status=400)
        
        saved_count = 0
        skipped_count = 0
        failed_answers = []
        
        for answer_data in answers:
            try:
                question_id = answer_data.get('question_id')
                is_correct = answer_data.get('is_correct', False)
                game_score = answer_data.get('game_score', 0)
                time_taken = answer_data.get('time_taken', 0)
                
                if not question_id:
                    failed_answers.append({'answer': answer_data, 'error': 'Missing question_id'})
                    continue
                
                # Check if the question still exists and is active
                try:
                    question = Question.objects.get(id=question_id, is_active=True)
                except Question.DoesNotExist:
                    # Question was deleted or deactivated - skip silently
                    logger.warning(f"Question {question_id} not found or inactive - skipping in batch")
                    skipped_count += 1
                    continue
                
                # Save the game session
                GameSession.objects.create(
                    student=student,
                    question=question,
                    subject=question.subject,
                    is_correct=is_correct,
                    game_score=game_score,
                    time_taken_seconds=time_taken
                )
                saved_count += 1
                
            except Exception as e:
                logger.error(f"Error saving individual answer in batch: {str(e)}", exc_info=True)
                failed_answers.append({'answer': answer_data, 'error': str(e)})
        
        response_data = {
            'success': True,
            'saved_count': saved_count,
            'skipped_count': skipped_count,
            'total_count': len(answers),
            'message': f'Saved {saved_count} of {len(answers)} answers successfully'
        }
        
        if skipped_count > 0:
            response_data['message'] += f' ({skipped_count} questions no longer available)'
        
        if failed_answers:
            response_data['failed_answers'] = failed_answers
            response_data['partial_success'] = True
        
        return JsonResponse(response_data)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error in batch save answers: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to save answers'}, status=500)


@login_required
@require_http_methods(["POST"])
def dino_game_complete_quiz(request):
    """API endpoint to complete a quiz and update QuizAttempt record"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        subject_id = data.get('subject_id')
        folder_id = data.get('folder_id')  # Can be None/empty for "All Questions"
        total_score = data.get('total_score', 0)
        total_questions = data.get('total_questions', 0)
        correct_answers = data.get('correct_answers', 0)
        
        if not subject_id:
            return JsonResponse({'error': 'subject_id is required'}, status=400)
        
        # Get the subject
        try:
            subject = Subject.objects.get(id=subject_id, is_active=True)
        except Subject.DoesNotExist:
            return JsonResponse({'error': 'Subject not found'}, status=404)
        
        # Get the folder if specified
        folder = None
        if folder_id:
            try:
                folder = QuestionFolder.objects.get(id=int(folder_id), is_active=True)
            except (ValueError, QuestionFolder.DoesNotExist):
                pass
        
        # Get or create QuizAttempt record
        quiz_attempt, created = QuizAttempt.objects.get_or_create(
            student=student,
            folder=folder,
            subject=subject,
            defaults={
                'attempt_count': 0,
                'highest_score': 0,
                'total_questions_answered': 0,
                'correct_answers': 0,
            }
        )
        
        # Increment attempt count
        quiz_attempt.attempt_count += 1
        
        # Calculate exam score: 1 point per correct answer (1 question = 1 point)
        exam_score = correct_answers
        
        # Update highest score if this attempt is better
        # Use correct_answers as the primary score (1 point per question)
        if exam_score > quiz_attempt.highest_score:
            quiz_attempt.highest_score = exam_score
            quiz_attempt.total_questions_answered = total_questions
            quiz_attempt.correct_answers = correct_answers
        
        quiz_attempt.save()
        
        return JsonResponse({
            'success': True,
            'message': 'Quiz completed successfully',
            'attempt_count': quiz_attempt.attempt_count,
            'highest_score': quiz_attempt.highest_score,
            'exam_score': exam_score,  # Return exam score (1 point per correct answer)
            'is_new_high_score': exam_score > (quiz_attempt.highest_score - exam_score),
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error completing quiz: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to complete quiz'}, status=500)


@login_required
@require_http_methods(["POST"])
def save_quiz_session(request):
    """Save in-progress quiz session data for auto-save and recovery"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        subject_id = data.get('subject_id')
        folder_id = data.get('folder_id')
        session_key = data.get('session_key')
        answers_data = data.get('answers_data', [])
        player_state = data.get('player_state', {})
        timer_data = data.get('timer_data', {})
        question_bank = data.get('question_bank', [])
        used_question_ids = data.get('used_question_ids', [])
        current_question_index = data.get('current_question_index', 0)
        
        if not subject_id or not session_key:
            return JsonResponse({'error': 'subject_id and session_key are required'}, status=400)
        
        # Get the subject
        try:
            subject = Subject.objects.get(id=subject_id)
        except Subject.DoesNotExist:
            return JsonResponse({'error': 'Subject not found'}, status=404)
        
        # Get folder if provided
        folder = None
        if folder_id:
            try:
                folder = QuestionFolder.objects.get(id=folder_id)
            except (ValueError, QuestionFolder.DoesNotExist):
                pass
        
        # Set expiration time (24 hours from now)
        expires_at = timezone.now() + timezone.timedelta(hours=24)
        
        # Create or update active quiz session
        from attendance.models import QuizReviewSession
        quiz_session, created = QuizReviewSession.objects.update_or_create(
            student=student,
            session_key=session_key,
            defaults={
                'subject': subject,
                'folder': folder,
                'answers_data': answers_data,
                'player_state': player_state,
                'timer_data': timer_data,
                'expires_at': expires_at,
                # Store additional quiz state for recovery
                'question_bank': question_bank,
                'used_question_ids': used_question_ids,
                'current_question_index': current_question_index,
                'is_active_quiz': True,  # Flag to distinguish from review sessions
            }
        )
        
        return JsonResponse({
            'success': True,
            'message': 'Quiz session saved successfully',
            'session_key': session_key,
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error saving quiz session: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to save quiz session'}, status=500)


@login_required
@require_http_methods(["POST"])
def save_cross_device_quiz_state(request):
    """
    Save quiz state for cross-device continuity.
    Allows student to continue quiz from any device (laptop, mobile, etc.)
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        subject_id = data.get('subject_id')
        folder_id = data.get('folder_id')
        state_key = data.get('state_key')
        
        if not subject_id or not state_key:
            return JsonResponse({'error': 'subject_id and state_key are required'}, status=400)
        
        # Get subject
        try:
            subject = Subject.objects.get(id=subject_id)
        except Subject.DoesNotExist:
            return JsonResponse({'error': 'Subject not found'}, status=404)
        
        # Get folder if provided
        folder = None
        if folder_id:
            try:
                folder = QuestionFolder.objects.get(id=folder_id)
            except (ValueError, QuestionFolder.DoesNotExist):
                pass
        
        # Get device info
        user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]
        ip_address = get_client_ip(request)
        
        # Set expiration (24 hours from now)
        expires_at = timezone.now() + timezone.timedelta(hours=24)
        
        # Update or create quiz state
        quiz_state, created = CrossDeviceQuizState.objects.update_or_create(
            student=student,
            subject=subject,
            folder=folder,
            state_key=state_key,
            defaults={
                'current_question_index': data.get('current_question_index', 0),
                'question_bank': data.get('question_bank', []),
                'used_question_ids': data.get('used_question_ids', []),
                'answers_data': data.get('answers_data', {}),
                'current_score': data.get('current_score', 0),
                'correct_count': data.get('correct_count', 0),
                'wrong_count': data.get('wrong_count', 0),
                'time_remaining_seconds': data.get('time_remaining_seconds'),
                'last_device_info': user_agent,
                'last_ip_address': ip_address,
                'is_completed': data.get('is_completed', False),
                'is_active': True,
                'expires_at': expires_at,
            }
        )
        
        action = "created" if created else "updated"
        logger.info(f"Quiz state {action} for {student.name} - {subject.code} (key: {state_key})")
        
        return JsonResponse({
            'success': True,
            'message': f'Quiz state saved successfully (from {ip_address})',
            'state_key': state_key,
            'action': action,
            'progress': quiz_state.get_progress_percentage(),
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error saving cross-device quiz state: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to save quiz state'}, status=500)


@login_required
@require_http_methods(["GET", "POST"])
def load_cross_device_quiz_state(request):
    """
    Load quiz state for cross-device continuity.
    Returns the saved state so student can continue from where they left off.
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        if request.method == 'POST':
            data = json.loads(request.body)
            state_key = data.get('state_key')
        else:
            state_key = request.GET.get('state_key')
        
        subject_id = request.POST.get('subject_id') or request.GET.get('subject_id')
        folder_id = request.POST.get('folder_id') or request.GET.get('folder_id')
        
        if not state_key:
            return JsonResponse({'error': 'state_key is required'}, status=400)
        
        # Try to load by state_key
        try:
            quiz_state = CrossDeviceQuizState.objects.get(
                student=student,
                state_key=state_key,
                is_active=True
            )
            
            # Check if expired
            if quiz_state.is_expired():
                quiz_state.is_active = False
                quiz_state.save()
                return JsonResponse({
                    'success': False,
                    'message': 'Quiz state has expired',
                    'expired': True
                })
            
            # Update last device info
            user_agent = request.META.get('HTTP_USER_AGENT', '')[:500]
            ip_address = get_client_ip(request)
            quiz_state.last_device_info = user_agent
            quiz_state.last_ip_address = ip_address
            quiz_state.save(update_fields=['last_device_info', 'last_ip_address', 'last_updated'])
            
            return JsonResponse({
                'success': True,
                'message': 'Quiz state loaded successfully',
                'state': {
                    'state_key': quiz_state.state_key,
                    'current_question_index': quiz_state.current_question_index,
                    'question_bank': quiz_state.question_bank,
                    'used_question_ids': quiz_state.used_question_ids,
                    'answers_data': quiz_state.answers_data,
                    'current_score': quiz_state.current_score,
                    'correct_count': quiz_state.correct_count,
                    'wrong_count': quiz_state.wrong_count,
                    'time_remaining_seconds': quiz_state.time_remaining_seconds,
                    'is_completed': quiz_state.is_completed,
                    'progress': quiz_state.get_progress_percentage(),
                    'time_started': quiz_state.time_started.isoformat(),
                    'last_updated': quiz_state.last_updated.isoformat(),
                }
            })
            
        except CrossDeviceQuizState.DoesNotExist:
            # No saved state found
            return JsonResponse({
                'success': False,
                'message': 'No saved quiz state found',
                'state': None
            })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error loading cross-device quiz state: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to load quiz state'}, status=500)


@login_required
@require_http_methods(["POST"])
def complete_cross_device_quiz(request):
    """Mark quiz as completed and deactivate the state"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        state_key = data.get('state_key')
        
        if not state_key:
            return JsonResponse({'error': 'state_key is required'}, status=400)
        
        quiz_state = CrossDeviceQuizState.objects.get(
            student=student,
            state_key=state_key,
            is_active=True
        )
        
        quiz_state.is_completed = True
        quiz_state.is_active = False
        quiz_state.save()
        
        logger.info(f"Quiz completed for {student.name} - state_key: {state_key}")
        
        return JsonResponse({
            'success': True,
            'message': 'Quiz marked as completed'
        })
        
    except CrossDeviceQuizState.DoesNotExist:
        return JsonResponse({'error': 'Quiz state not found'}, status=404)
    except Exception as e:
        logger.error(f"Error completing quiz: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to complete quiz'}, status=500)


@login_required
@require_http_methods(["POST"])
def save_quiz_review_session(request):
    """Save quiz review session data to prevent data loss on refresh"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        subject_id = data.get('subject_id')
        folder_id = data.get('folder_id')
        session_key = data.get('session_key')
        answers_data = data.get('answers_data', [])
        player_state = data.get('player_state', {})
        timer_data = data.get('timer_data', {})
        
        if not subject_id or not session_key:
            return JsonResponse({'error': 'subject_id and session_key are required'}, status=400)
        
        # Return response immediately without waiting for database operation
        # This prevents blocking the student's UI
        response = JsonResponse({
            'success': True,
            'message': 'Review session saved successfully',
            'session_key': session_key,
        })
        
        # Save to database asynchronously in background thread
        import threading
        def save_in_background():
            try:
                from django.db import connection
                # Close the connection in the thread to avoid sharing
                connection.close()
                
                # Get the subject
                try:
                    subject = Subject.objects.get(id=subject_id, is_active=True)
                except Subject.DoesNotExist:
                    logger.error(f"Subject not found: {subject_id}")
                    return
                
                # Get the folder if specified
                folder = None
                if folder_id:
                    try:
                        folder = QuestionFolder.objects.get(id=int(folder_id), is_active=True)
                    except (ValueError, QuestionFolder.DoesNotExist):
                        pass
                
                # Set expiration time (24 hours from now)
                expires_at = timezone.now() + timezone.timedelta(hours=24)
                
                # Create or update review session with retry logic
                from attendance.models import QuizReviewSession
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        review_session, created = QuizReviewSession.objects.update_or_create(
                            student=student,
                            session_key=session_key,
                            defaults={
                                'subject': subject,
                                'folder': folder,
                                'answers_data': answers_data,
                                'player_state': player_state,
                                'timer_data': timer_data,
                                'expires_at': expires_at,
                            }
                        )
                        break  # Success, exit retry loop
                    except Exception as e:
                        if attempt < max_retries - 1:
                            import time
                            time.sleep(0.1 * (attempt + 1))  # Exponential backoff
                        else:
                            logger.error(f"Error saving review session after {max_retries} attempts: {str(e)}")
            except Exception as e:
                logger.error(f"Error in background save: {str(e)}")
        
        # Start background thread
        thread = threading.Thread(target=save_in_background)
        thread.daemon = True
        thread.start()
        
        return response
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error saving review session: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to save review session'}, status=500)


@login_required
@require_http_methods(["GET"])
def get_quiz_review_session(request):
    """Retrieve saved quiz review session or active quiz session data"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        session_key = request.GET.get('session_key')
        
        if not session_key:
            return JsonResponse({'error': 'session_key is required'}, status=400)
        
        # Get the review session
        from attendance.models import QuizReviewSession
        try:
            review_session = QuizReviewSession.objects.get(
                student=student,
                session_key=session_key
            )
        except QuizReviewSession.DoesNotExist:
            return JsonResponse({'error': 'Session not found'}, status=404)
        
        # Check if session has expired
        if review_session.is_expired():
            review_session.delete()
            return JsonResponse({'error': 'Session has expired'}, status=410)
        
        response_data = {
            'success': True,
            'subject_id': review_session.subject.id,
            'folder_id': review_session.folder.id if review_session.folder else None,
            'answers_data': review_session.answers_data,
            'player_state': review_session.player_state,
            'timer_data': review_session.timer_data,
        }
        
        # Include quiz-specific data if it's an active quiz session
        if hasattr(review_session, 'is_active_quiz') and review_session.is_active_quiz:
            response_data['is_active_quiz'] = True
            response_data['question_bank'] = getattr(review_session, 'question_bank', [])
            response_data['used_question_ids'] = getattr(review_session, 'used_question_ids', [])
            response_data['current_question_index'] = getattr(review_session, 'current_question_index', 0)
        
        return JsonResponse(response_data)
        
    except Exception as e:
        logger.error(f"Error retrieving review session: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to retrieve review session'}, status=500)


@login_required
@require_http_methods(["POST"])
def clear_quiz_review_session(request):
    """Clear quiz review session after successful submission"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        session_key = data.get('session_key')
        
        if not session_key:
            return JsonResponse({'error': 'session_key is required'}, status=400)
        
        # Delete the review session
        from attendance.models import QuizReviewSession
        deleted_count, _ = QuizReviewSession.objects.filter(
            student=student,
            session_key=session_key
        ).delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Review session cleared successfully',
            'deleted': deleted_count > 0,
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error clearing review session: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to clear review session'}, status=500)


@login_required
@require_http_methods(["POST"])
def dino_game_log_violation(request):
    """
    API endpoint to log quiz violations (tab switching, etc.)
    Implements retry logic to handle database lock errors.
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        violation_type = data.get('violation_type', 'tab_switch')
        timestamp_str = data.get('timestamp')
        subject_id = data.get('subject_id')
        folder_id = data.get('folder_id')
        session_key = data.get('session_key', f"session_{timezone.now().timestamp()}")
        
        # DEBUG: Log incoming request
        logger.info(f"[VIOLATION DEBUG] Received request - Student: {student.name}, Session: {session_key}, Type: {violation_type}")
        
        # Get subject and folder if provided
        subject = None
        folder = None
        
        if subject_id:
            try:
                subject = Subject.objects.get(id=subject_id, is_active=True)
            except Subject.DoesNotExist:
                pass
        
        if folder_id:
            try:
                folder = QuestionFolder.objects.get(id=int(folder_id), is_active=True)
            except (ValueError, QuestionFolder.DoesNotExist):
                pass
        
        # Retry logic for database locks
        import time
        from attendance.models import QuizViolation
        from django.db.models import F
        from django.db.utils import OperationalError
        
        max_retries = 3
        retry_count = 0
        violation = None
        created = False
        
        while retry_count < max_retries:
            try:
                # Create or update violation record with atomic transaction
                with transaction.atomic():
                    # Try to get existing violation first with lock
                    violation = QuizViolation.objects.select_for_update(nowait=False).filter(
                        student=student,
                        session_key=session_key,
                        violation_type=violation_type
                    ).first()
                    
                    if violation:
                        # DEBUG: Log before update
                        old_count = violation.violation_count
                        logger.info(f"[VIOLATION DEBUG] Found existing record ID={violation.id}, current count={old_count}")
                        
                        # Increment the count using update() method with F expression
                        updated_rows = QuizViolation.objects.filter(id=violation.id).update(
                            violation_count=F('violation_count') + 1,
                            subject=subject,
                            folder=folder,
                            additional_data={
                                'timestamp': timestamp_str,
                                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                            },
                            timestamp=timezone.now()
                        )
                        # Refresh to get the updated values
                        violation.refresh_from_db()
                        logger.info(f"[VIOLATION DEBUG] Updated {updated_rows} row(s), new count={violation.violation_count}")
                        created = False
                    else:
                        # Create new violation (start from 0 so first violation doesn't count)
                        logger.info(f"[VIOLATION DEBUG] Creating new violation record")
                        violation = QuizViolation.objects.create(
                            student=student,
                            session_key=session_key,
                            violation_type=violation_type,
                            violation_count=0,
                            subject=subject,
                            folder=folder,
                            additional_data={
                                'timestamp': timestamp_str,
                                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                            }
                        )
                        logger.info(f"[VIOLATION DEBUG] Created new record ID={violation.id}, count={violation.violation_count}")
                        created = True
                
                # Success - break out of retry loop
                break
                
            except OperationalError as e:
                retry_count += 1
                if 'database is locked' in str(e).lower():
                    if retry_count < max_retries:
                        # Exponential backoff: wait 0.1s, then 0.2s, then 0.4s
                        wait_time = 0.1 * (2 ** (retry_count - 1))
                        logger.warning(f"Database locked, retrying in {wait_time}s (attempt {retry_count}/{max_retries})")
                        time.sleep(wait_time)
                    else:
                        # Max retries reached
                        logger.error(f"Database locked after {max_retries} retries: {str(e)}")
                        raise
                else:
                    # Different operational error, don't retry
                    raise
        
        # Log to console for monitoring
        logger.warning(
            f"Quiz violation logged: {student.name} ({student.rfid_id}) - "
            f"{violation.get_violation_type_display()} - Count: {violation.violation_count}"
        )
        
        return JsonResponse({
            'success': True,
            'violation_id': violation.id,
            'total_count': violation.violation_count,
            'message': 'Violation logged successfully'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error logging violation: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to log violation'}, status=500)


@login_required
@require_http_methods(["POST"])
def dino_game_get_violation_count(request):
    """API endpoint to get current violation count for a session
    
    IMPORTANT: Every call to this endpoint automatically increments the violation count by 1.
    This counts as a violation attempt because the student is checking their violation status.
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        session_key = data.get('session_key')
        
        if not session_key:
            return JsonResponse({'error': 'session_key is required'}, status=400)
        
        # Get or create the violation record for this session
        from attendance.models import QuizViolation
        from django.db.models import F
        
        # Automatically increment violation count by 1 on every call
        violation, created = QuizViolation.objects.get_or_create(
            student=student,
            session_key=session_key,
            violation_type='tab_switch',
            defaults={'violation_count': 1}
        )
        
        if not created:
            # Increment the violation count atomically
            violation.violation_count = F('violation_count') + 1
            violation.save(update_fields=['violation_count'])
            # Refresh to get the updated count
            violation.refresh_from_db()
        
        return JsonResponse({
            'success': True,
            'count': violation.violation_count,
            'session_key': session_key,
            'auto_incremented': True
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error getting violation count: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to get violation count'}, status=500)


@login_required
@require_http_methods(["GET"])
def dino_game_get_violations(request):
    """API endpoint to get current violation count for a session"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        session_key = request.GET.get('session_key')
        
        if not session_key:
            return JsonResponse({'error': 'session_key is required'}, status=400)
        
        # Get the violation record for this session
        from attendance.models import QuizViolation
        
        try:
            violation = QuizViolation.objects.get(
                student=student,
                session_key=session_key,
                violation_type='tab_switch'
            )
            
            return JsonResponse({
                'success': True,
                'violation_count': violation.violation_count,
                'session_key': session_key
            })
        except QuizViolation.DoesNotExist:
            # No violations yet for this session
            return JsonResponse({
                'success': True,
                'violation_count': 0,
                'session_key': session_key
            })
        
    except Exception as e:
        logger.error(f"Error getting violations: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to get violations'}, status=500)


@login_required
@require_http_methods(["POST"])
def dino_game_screenshot_protection(request):
    """
    API endpoint to verify screenshot protection is active during quiz/review sessions.
    This endpoint is called periodically to ensure students cannot take screenshots
    of exam questions.
    
    Implements rate limiting and caching to prevent server overload from polling.
    
    Note: This endpoint is lenient and doesn't strictly validate session existence
    since quiz sessions may not be stored in Django session (they use violation session keys).
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        session_key = data.get('session_key')
        mode = data.get('mode', 'quiz')  # 'quiz' or 'review'
        
        if not session_key:
            return JsonResponse({'error': 'session_key is required'}, status=400)
        
        # Rate limiting: prevent excessive calls from same student/session
        rate_limit_key = f'screenshot_protection_check_{student.id}_{session_key}'
        last_check = cache.get(rate_limit_key)
        
        if last_check:
            # Reject if called within last 20 seconds (client should call every 60s)
            return JsonResponse({
                'success': True,
                'protection_active': True,
                'mode': mode,
                'message': 'Screenshot protection is active (cached)',
                'timestamp': timezone.now().isoformat(),
                'rate_limited': True
            })
        
        # Set rate limit cache (20 second cooldown)
        cache.set(rate_limit_key, timezone.now().isoformat(), 20)
        
        # Log screenshot protection check (debug level to reduce noise)
        logger.debug(f"Screenshot protection check - Student: {student.student_id or student.rfid_id}, Session: {session_key}, Mode: {mode}")
        
        # Check if there's an active quiz/violation session in the database
        # This is more reliable than checking Django session storage
        from datetime import timedelta
        recent_threshold = timezone.now() - timedelta(hours=2)
        
        # Check if student has any recent violations or quiz activity for this session
        has_activity = QuizViolation.objects.filter(
            student=student,
            session_key=session_key,
            timestamp__gte=recent_threshold
        ).exists()
        
        # If no recent activity, check if session key pattern is valid
        # Valid session keys start with 'viol_session_'
        is_valid_session_key = session_key.startswith('viol_session_')
        
        # As long as they have a valid session key format or recent activity,
        # screenshot protection is considered active
        protection_active = is_valid_session_key or has_activity
        
        # Return success - screenshot protection is active
        return JsonResponse({
            'success': True,
            'protection_active': protection_active,
            'mode': mode,
            'message': 'Screenshot protection is active' if protection_active else 'No recent quiz activity',
            'timestamp': timezone.now().isoformat()
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error in screenshot protection check: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to verify screenshot protection'}, status=500)


@login_required
@require_http_methods(["POST"])
def dino_game_log_screenshot_attempt(request):
    """
    API endpoint to log screenshot attempts during quiz/review sessions.
    This tracks when students attempt to take screenshots on mobile devices.
    Uses atomic increment with retry logic to prevent race conditions and handle DB locks.
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        data = json.loads(request.body)
        session_key = data.get('session_key')
        subject_id = data.get('subject_id')
        folder_id = data.get('folder_id')
        detection_method = data.get('detection_method', 'unknown')  # visibility, blur, gesture, etc.
        
        if not session_key:
            return JsonResponse({'error': 'session_key is required'}, status=400)
        
        # Get subject and folder if provided
        subject = None
        folder = None
        if subject_id:
            try:
                subject = Subject.objects.get(id=subject_id)
            except Subject.DoesNotExist:
                pass
        
        if folder_id:
            try:
                folder = QuestionFolder.objects.get(id=folder_id)
            except QuestionFolder.DoesNotExist:
                pass
        
        # Retry logic for database locks
        import time
        from django.db.models import F
        from django.db.utils import OperationalError
        
        max_retries = 3
        retry_count = 0
        violation = None
        
        while retry_count < max_retries:
            try:
                # Use atomic transaction to prevent race conditions
                with transaction.atomic():
                    # Try to get existing violation with lock
                    violation = QuizViolation.objects.select_for_update(nowait=False).filter(
                        student=student,
                        session_key=session_key,
                        violation_type='screenshot'
                    ).first()
                    
                    if violation:
                        # Atomically increment the count using F expression
                        QuizViolation.objects.filter(id=violation.id).update(
                            violation_count=F('violation_count') + 1,
                            subject=subject,
                            folder=folder,
                            additional_data={
                                'detection_method': detection_method,
                                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                                'last_detected': timezone.now().isoformat()
                            },
                            timestamp=timezone.now()
                        )
                        # Refresh to get updated values
                        violation.refresh_from_db()
                    else:
                        # Create new violation
                        violation = QuizViolation.objects.create(
                            student=student,
                            session_key=session_key,
                            violation_type='screenshot',
                            subject=subject,
                            folder=folder,
                            violation_count=1,
                            additional_data={
                                'detection_method': detection_method,
                                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                                'first_detected': timezone.now().isoformat()
                            }
                        )
                
                # Success - break out of retry loop
                break
                
            except OperationalError as e:
                retry_count += 1
                if 'database is locked' in str(e).lower():
                    if retry_count < max_retries:
                        # Exponential backoff: wait 0.1s, then 0.2s, then 0.4s
                        wait_time = 0.1 * (2 ** (retry_count - 1))
                        logger.warning(f"Database locked, retrying in {wait_time}s (attempt {retry_count}/{max_retries})")
                        time.sleep(wait_time)
                    else:
                        # Max retries reached
                        logger.error(f"Database locked after {max_retries} retries: {str(e)}")
                        raise
                else:
                    # Different operational error, don't retry
                    raise
        
        # Invalidate cache after successful write
        cache_key = f'screenshot_count_{student.id}_{session_key}'
        cache.delete(cache_key)
        
        logger.warning(
            f"Screenshot attempt detected - Student: {student.student_id or student.rfid_id}, "
            f"Session: {session_key}, Count: {violation.violation_count}, "
            f"Method: {detection_method}"
        )
        
        return JsonResponse({
            'success': True,
            'violation_count': violation.violation_count,
            'session_key': session_key,
            'message': 'Screenshot attempt logged'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        logger.error(f"Error logging screenshot attempt: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to log screenshot attempt'}, status=500)


@login_required
@require_http_methods(["GET"])
def dino_game_get_screenshot_count(request):
    """
    API endpoint to get screenshot attempt count for current session.
    Automatically increments the count by 1 when called.
    """
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    try:
        session_key = request.GET.get('session_key')
        
        if not session_key:
            return JsonResponse({'error': 'session_key is required'}, status=400)
        
        # Automatically increment screenshot count when this endpoint is called
        import time
        from django.db.models import F
        from django.db.utils import OperationalError
        
        max_retries = 3
        retry_count = 0
        violation = None
        
        while retry_count < max_retries:
            try:
                # Use atomic transaction to prevent race conditions
                with transaction.atomic():
                    # Try to get existing violation with lock
                    violation = QuizViolation.objects.select_for_update(nowait=False).filter(
                        student=student,
                        session_key=session_key,
                        violation_type='screenshot'
                    ).first()
                    
                    if violation:
                        # Atomically increment the count using F expression
                        QuizViolation.objects.filter(id=violation.id).update(
                            violation_count=F('violation_count') + 1,
                            additional_data={
                                'detection_method': 'auto_increment_on_get',
                                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                                'last_detected': timezone.now().isoformat()
                            },
                            timestamp=timezone.now()
                        )
                        # Refresh to get updated values
                        violation.refresh_from_db()
                    else:
                        # Create new violation with count 1
                        violation = QuizViolation.objects.create(
                            student=student,
                            session_key=session_key,
                            violation_type='screenshot',
                            violation_count=1,
                            additional_data={
                                'detection_method': 'auto_increment_on_get',
                                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
                                'first_detected': timezone.now().isoformat()
                            }
                        )
                
                # Success - break out of retry loop
                break
                
            except OperationalError as e:
                retry_count += 1
                if 'database is locked' in str(e).lower():
                    if retry_count < max_retries:
                        # Exponential backoff
                        wait_time = 0.1 * (2 ** (retry_count - 1))
                        logger.warning(f"Database locked, retrying in {wait_time}s (attempt {retry_count}/{max_retries})")
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Database locked after {max_retries} retries: {str(e)}")
                        raise
                else:
                    raise
        
        # Invalidate cache after increment
        cache_key = f'screenshot_count_{student.id}_{session_key}'
        cache.delete(cache_key)
        
        count = violation.violation_count if violation else 0
        
        logger.warning(
            f"Screenshot count auto-incremented - Student: {student.student_id or student.rfid_id}, "
            f"Session: {session_key}, Count: {count}"
        )
        
        return JsonResponse({
            'success': True,
            'screenshot_count': count,
            'session_key': session_key
        })
        
    except Exception as e:
        logger.error(f"Error getting screenshot count: {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Failed to get screenshot count'}, status=500)


@login_required
def student_suggest_feature(request):
    """Separate page for students to submit feature suggestions/feedback"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')

    if request.method == 'POST':
        form = FeatureSuggestionForm(request.POST)
        if form.is_valid():
            suggestion = form.save(commit=False)
            suggestion.student = student
            suggestion.save()
            messages.success(request, "Feature suggestion submitted — thank you for the feedback!")
            return redirect('student_suggest_feature')
    else:
        form = FeatureSuggestionForm()

    suggestions = FeatureSuggestion.objects.filter(student=student).order_by('-created_at')

    context = {
        'student': student,
        'suggestion_form': form,
        'suggestions': suggestions,
    }
    return render(request, 'attendance/suggestion_form.html', context)

@login_required
def student_profile_view(request):
    """Student profile view with profile picture upload"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Auto-populate first_name and last_name from student.name if user fields are empty
    if not request.user.first_name and not request.user.last_name and student.name:
        name_parts = student.name.strip().split(None, 1)  # Split on first space
        if len(name_parts) == 2:
            request.user.first_name = name_parts[0].title()
            request.user.last_name = name_parts[1].title()
        elif len(name_parts) == 1:
            request.user.first_name = name_parts[0].title()
            request.user.last_name = ''
        request.user.save()
    
    if request.method == 'POST':
        if 'upload_picture' in request.POST:
            cropped_image_data = request.POST.get('cropped_image')
            profile_picture = request.FILES.get('profile_picture')

            try:
                logger.info(
                    "Student profile upload POST received | student_id=%s has_cropped=%s has_file=%s",
                    student.id,
                    bool(cropped_image_data),
                    bool(profile_picture),
                )
            except Exception:
                pass

            # Prefer cropped image data if provided
            if cropped_image_data:
                try:
                    header, encoded = cropped_image_data.split(';base64,')
                    mime_type = header.replace('data:', '') or 'image/jpeg'
                    image_bytes = base64.b64decode(encoded)

                    if len(image_bytes) > 5 * 1024 * 1024:
                        messages.error(request, "Image size must be less than 5MB.")
                        profile_picture = None
                    else:
                        # Determine file extension based on MIME type
                        ext = 'jpg'
                        if 'png' in mime_type:
                            ext = 'png'
                        elif 'gif' in mime_type:
                            ext = 'gif'

                        profile_picture = SimpleUploadedFile(
                            f"profile_cropped_{student.id}.{ext}",
                            image_bytes,
                            content_type=mime_type
                        )
                except Exception as exc:
                    logger.exception("Failed to decode cropped image", exc_info=exc)
                    # Fall back to original uploaded file if available
                    fallback_file = request.FILES.get('profile_picture')
                    if fallback_file:
                        messages.warning(request, "Could not process cropped image. Using original upload instead.")
                        profile_picture = fallback_file
                    else:
                        messages.error(request, "Could not process cropped image. Please try again.")
                        profile_picture = None

            if profile_picture:
                # Validate file size (max 5MB)
                if profile_picture.size > 5 * 1024 * 1024:
                    messages.error(request, "Image size must be less than 5MB.")
                    return redirect('student_profile')
                else:
                    # Validate file type
                    allowed_types = [
                        'image/jpeg', 'image/jpg', 'image/pjpeg',  # jpeg variants
                        'image/png', 'image/x-png',                 # png variants
                        'image/gif'
                    ]
                    if profile_picture.content_type not in allowed_types:
                        messages.error(request, "Please upload a valid image file (JPEG, PNG, or GIF).")
                        return redirect('student_profile')
                    else:
                        try:
                            # Store old profile picture path BEFORE assigning new one
                            old_picture_path = None
                            if student.profile_picture:
                                try:
                                    old_picture_path = student.profile_picture.path
                                except Exception:
                                    pass
                            
                            # Assign the new profile picture
                            student.profile_picture = profile_picture
                            
                            # Save the student instance (this will trigger optimization in model's save method)
                            student.save()
                            
                            # Refresh from database to ensure we have the latest state
                            student.refresh_from_db()
                            
                            # Delete old profile picture AFTER saving new one to prevent duplicates
                            if old_picture_path and os.path.isfile(old_picture_path):
                                try:
                                    # Make sure we're not deleting the newly uploaded file
                                    current_path = student.profile_picture.path if student.profile_picture else None
                                    if old_picture_path != current_path:
                                        os.remove(old_picture_path)
                                        logger.info(f"Deleted old profile picture: {old_picture_path}")
                                except Exception as e:
                                    logger.warning(f"Failed to delete old profile picture: {e}")
                            
                            messages.success(request, "Profile picture uploaded successfully!")
                            logger.info(f"Profile picture updated for student {student.id}: {student.profile_picture.name if student.profile_picture else 'None'}")
                        except Exception as e:
                            logger.exception(f"Error uploading profile picture for student {student.id}: {str(e)}")
                            messages.error(request, f"Failed to upload profile picture. Please try again.")
                        
                        return redirect('student_profile')
            else:
                messages.error(request, "Please select an image file.")
                return redirect('student_profile')
        
        elif 'remove_picture' in request.POST:
            if student.profile_picture:
                try:
                    # Delete the physical file
                    if os.path.isfile(student.profile_picture.path):
                        os.remove(student.profile_picture.path)
                        logger.info(f"Deleted profile picture: {student.profile_picture.path}")
                except Exception as e:
                    logger.warning(f"Failed to delete profile picture: {e}")
                
                student.profile_picture = None
                student.save()
                messages.success(request, "Profile picture removed successfully!")
            return redirect('student_profile')
        
        elif 'update_profile' in request.POST:
            # Update user information
            first_name = request.POST.get('first_name', '').strip().title()
            last_name = request.POST.get('last_name', '').strip().title()
            email = request.POST.get('email', '').strip()
            birthday = request.POST.get('birthday', '').strip()

            request.user.first_name = first_name
            request.user.last_name = last_name
            request.user.email = email
            request.user.save()

            # Update student information
            # Automatically update student.name from first_name + last_name
            full_name = f"{first_name} {last_name}".strip()
            if full_name:
                student.name = full_name
            student.email = email
            student.birthday = birthday if birthday else student.birthday
            student.email_opt_in = bool(request.POST.get('email_opt_in'))
            student.save()

            messages.success(request, "Profile updated successfully!")
            return redirect('student_profile')
        
        elif 'change_password' in request.POST:
            old_password = request.POST.get('old_password')
            new_password = request.POST.get('new_password')
            confirm_password = request.POST.get('confirm_password')
            
            if not request.user.check_password(old_password):
                messages.error(request, "Old password is incorrect.")
            elif new_password != confirm_password:
                messages.error(request, "New passwords do not match.")
            elif len(new_password) < 8:
                messages.error(request, "Password must be at least 8 characters.")
            else:
                request.user.set_password(new_password)
                request.user.save()
                messages.success(request, "Password changed successfully! Please login again.")
                logout(request)
                return redirect('student_login')
        
        elif 'set_regular_status' in request.POST:
            # Set student status to Regular or Irregular
            new_status = request.POST.get('set_regular_status')
            if new_status == 'regular':
                student.is_regular = True
                messages.success(request, "Student status set to Regular! You can now enroll in subjects assigned to your section.")
            elif new_status == 'irregular':
                student.is_regular = False
                messages.success(request, "Student status set to Irregular! You can now enroll in all available subjects for the semester.")
            student.save()
            return redirect('student_profile')
    
    # Add cache buster for profile picture to prevent browser caching issues
    import time
    cache_buster = int(time.time())
    
    context = {
        'student': student,
        'cache_buster': cache_buster,
    }
    return render(request, 'attendance/student_profile.html', context)

@login_required
def update_student_birthday(request):
    """AJAX endpoint to update student birthday"""
    if request.method == 'POST':
        try:
            student = request.user.student_profile
        except Student.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Student profile not found.'}, status=400)

        birthday = request.POST.get('birthday', '').strip()

        if not birthday:
            return JsonResponse({'success': False, 'message': 'Please provide a date of birth.'}, status=400)

        try:
            # Parse incoming date string (expecting YYYY-MM-DD from <input type="date">)
            from datetime import datetime

            try:
                parsed_date = datetime.strptime(birthday, '%Y-%m-%d').date()
            except ValueError:
                return JsonResponse({'success': False, 'message': 'Invalid date format. Use YYYY-MM-DD.'}, status=400)

            # Validate and update birthday as a date object
            student.birthday = parsed_date
            student.save()
            return JsonResponse({
                'success': True,
                'message': 'Birthday saved successfully!',
                'birthday': parsed_date.strftime('%B %d, %Y')
            })
        except Exception as e:
            return JsonResponse({'success': False, 'message': f'Error saving birthday: {str(e)}'}, status=400)

    return JsonResponse({'success': False, 'message': 'Invalid request method.'}, status=400)

@login_required
@require_http_methods(["POST"])
def save_birthday_message(request):
    """AJAX endpoint to save birthday message to a classmate"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Student profile not found.'}, status=400)

    try:
        to_student_id = request.POST.get('to_student_id', '').strip()
        message = request.POST.get('message', '').strip()
        is_anonymous = request.POST.get('is_anonymous', 'false').lower() == 'true'

        if not to_student_id:
            return JsonResponse({'success': False, 'message': 'Invalid recipient.'}, status=400)

        if not message:
            return JsonResponse({'success': False, 'message': 'Please enter a message.'}, status=400)

        if len(message) > 500:
            return JsonResponse({'success': False, 'message': 'Message is too long (max 500 characters).'}, status=400)

        # Get the birthday student
        try:
            to_student = Student.objects.get(id=int(to_student_id))
        except (Student.DoesNotExist, ValueError):
            return JsonResponse({'success': False, 'message': 'Birthday student not found.'}, status=400)

        # Check if student hasn't already sent a message to this student today
        today = datetime.now().date()
        existing_message = BirthdayMessage.objects.filter(
            from_student=student,
            to_student=to_student,
            created_at__date=today
        ).first()

        if existing_message:
            # Update existing message
            existing_message.message = message
            existing_message.is_anonymous = is_anonymous
            existing_message.save()
            action = "updated"
        else:
            # Create new message
            birthday_message = BirthdayMessage.objects.create(
                from_student=student,
                to_student=to_student,
                message=message,
                is_anonymous=is_anonymous
            )
            action = "sent"

        return JsonResponse({
            'success': True,
            'message': f'Birthday message {action} successfully!',
            'action': action
        })

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error saving message: {str(e)}'}, status=400)

@login_required
def get_birthday_messages(request):
    """AJAX endpoint to fetch birthday messages for a student"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'success': False, 'message': 'Student profile not found.'}, status=400)

    try:
        student_id = request.GET.get('student_id', '').strip()

        if not student_id:
            return JsonResponse({'success': False, 'message': 'Invalid student ID.'}, status=400)

        # Get messages for the specific student (birthday celebrant)
        messages_list = BirthdayMessage.objects.filter(
            to_student_id=int(student_id)
        ).select_related('from_student').order_by('-created_at')

        messages_data = []
        for msg in messages_list:
            messages_data.append({
                'id': msg.id,
                'sender_name': msg.get_sender_name(),
                'message': msg.message,
                'is_anonymous': msg.is_anonymous,
                'created_at': msg.created_at.strftime('%b %d, %Y at %I:%M %p'),
                'created_at_short': msg.created_at.strftime('%I:%M %p')
            })

        return JsonResponse({
            'success': True,
            'messages': messages_data,
            'count': len(messages_data)
        })

    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Error fetching messages: {str(e)}'}, status=400)

@login_required
def student_birthday_messages(request):
    """View to display birthday messages received by the student"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')

    # Get all birthday messages received by this student, ordered by most recent
    messages_received = BirthdayMessage.objects.filter(
        to_student=student
    ).select_related('from_student').order_by('-created_at')

    # Organize messages by date
    messages_by_date = {}
    for msg in messages_received:
        date_key = msg.created_at.date()
        if date_key not in messages_by_date:
            messages_by_date[date_key] = []
        messages_by_date[date_key].append(msg)

    # Sort dates in descending order
    sorted_dates = sorted(messages_by_date.keys(), reverse=True)

    context = {
        'student': student,
        'messages_received': messages_received,
        'messages_by_date': messages_by_date,
        'sorted_dates': sorted_dates,
        'total_messages': messages_received.count(),
    }
    return render(request, 'attendance/student_birthday_messages.html', context)

@login_required
def student_history(request):
    """Student history view showing time-in/time-out records organized by week"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Get filter parameters
    subject_id = request.GET.get('subject_id', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    attendances_qs = filter_current_year_attendance(Attendance.objects.filter(student=student).select_related('subject'), request)
    
    # Filter by subject if provided
    if subject_id:
        try:
            attendances_qs = attendances_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    # At this point `attendances_qs` contains any persisted Attendance records;
    # we will also compute scheduled sessions within the selected date range and
    # create virtual Attendance objects with status 'ABSENT' for missing sessions
    # so the student history shows absences according to schedules and system settings.
    # Determine effective date range for absence computation
    settings_obj = get_cached_settings()

    try:
        if date_from:
            start_date = datetime.strptime(date_from, '%Y-%m-%d').date()
        else:
            start_date = settings_obj.semester_start_date
    except Exception:
        start_date = settings_obj.semester_start_date

    try:
        if date_to:
            end_date = datetime.strptime(date_to, '%Y-%m-%d').date()
        else:
            end_date = settings_obj.semester_end_date
    except Exception:
        end_date = settings_obj.semester_end_date

    # Clip range to semester bounds
    if start_date < settings_obj.semester_start_date:
        start_date = settings_obj.semester_start_date
    if end_date > settings_obj.semester_end_date:
        end_date = settings_obj.semester_end_date

    # Determine today's date and cap the generation of virtual absences
    # to sessions that are on or before the configured end-of-day time.
    # Use Manila time for consistency with attendance timestamps.
    manila_now = get_manila_now()
    today_date = manila_now.date()
    if end_date <= today_date:
        effective_end_for_absences = end_date
    else:
        try:
            if manila_now.time() >= settings_obj.class_end_time:
                effective_end_for_absences = today_date
            else:
                effective_end_for_absences = today_date - timedelta(days=1)
        except Exception:
            effective_end_for_absences = today_date - timedelta(days=1)

    # Get persisted attendances in the date range and optional subject filter
    attendances_qs = attendances_qs.filter(date__gte=start_date, date__lte=end_date)
    if subject_id:
        try:
            attendances_qs = attendances_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass

    # Build set of existing (subject_id, date) for quick lookup
    existing_keys = set(attendances_qs.values_list('subject_id', 'date'))

    # Collect scheduled sessions for each subject the student is enrolled in
    scheduled_sessions = []  # tuples of (subject, session_date)

    student_subjects = StudentSubject.objects.filter(student=student).select_related('subject')
    for ss in student_subjects:
        subject = ss.subject
        # Specific date schedules
        date_schedules = SubjectSchedule.objects.filter(subject=subject, date__isnull=False)
        for ds in date_schedules:
            sess_date = ds.date
            # Only consider scheduled dates within the requested range
            # and not in the future (use effective_end_for_absences)
            if start_date <= sess_date <= effective_end_for_absences:
                # apply optional subject filter
                if subject_id:
                    try:
                        if int(subject_id) != subject.id:
                            continue
                    except Exception:
                        pass
                scheduled_sessions.append((subject, sess_date))

        # Weekly schedules (day_of_week)
        weekly_schedules = SubjectSchedule.objects.filter(subject=subject, date__isnull=True)
        if weekly_schedules.exists():
            # iterate dates in range and add if weekday matches any schedule
            day_map = set([s.day_of_week for s in weekly_schedules if s.day_of_week is not None])
            if day_map:
                current = start_date
                # Only iterate up to effective_end_for_absences to avoid future dates
                while current <= effective_end_for_absences:
                    if current.weekday() in day_map:
                        if subject_id:
                            try:
                                if int(subject_id) != subject.id:
                                    current += timedelta(days=1)
                                    continue
                            except Exception:
                                pass
                        scheduled_sessions.append((subject, current))
                    current += timedelta(days=1)
        else:
            # Fallback to Subject.schedule_time_start existence (non-scheduled subjects)
            if subject.schedule_time_start and subject.schedule_time_end:
                # If there are no weekly schedules, assume daily between semester range? Skip to avoid false absences.
                pass

    # Persist scheduled sessions missing persisted records as ABSENT in the DB
    # (only up to today to avoid marking future sessions)
    try:
        with transaction.atomic():
            for subject, sess_date in scheduled_sessions:
                key = (subject.id, sess_date)
                if sess_date > today_date:
                    continue
                if key not in existing_keys:
                    # Create attendance row for the absent session (don't send emails here)
                    try:
                        Attendance.objects.get_or_create(
                            student=student,
                            subject=subject,
                            date=sess_date,
                            schedule=None,
                            defaults={'time_in': None, 'time_out': None, 'status': 'ABSENT'}
                        )
                    except Exception:
                        # Ignore individual create errors so history page still renders
                        logger.exception(f"Failed to persist absent for student {student.id} subject {subject.id} date {sess_date}")
        # Refresh persisted attendances queryset to include newly created ABSENT rows
        attendances_qs = Attendance.objects.filter(student=student, date__gte=start_date, date__lte=end_date).select_related('subject')
        if subject_id:
            try:
                attendances_qs = attendances_qs.filter(subject_id=int(subject_id))
            except (ValueError, TypeError):
                pass

    except Exception:
        # If the transaction fails for any reason, log and fall back to virtual absents
        logger.exception("Failed to persist virtual absences; falling back to virtual-only display.")
        # Create virtual absent Attendance objects for scheduled sessions missing persisted records
        virtual_absents = []
        for subject, sess_date in scheduled_sessions:
            key = (subject.id, sess_date)
            if sess_date > today_date:
                continue
            if key not in existing_keys:
                a = Attendance(
                    student=student,
                    subject=subject,
                    date=sess_date,
                    time_in=None,
                    time_out=None,
                    status='ABSENT'
                )
                virtual_absents.append(a)

        # Combine persisted attendances and virtual absents into a list for grouping
        attendances_list = list(attendances_qs) + virtual_absents
    else:
        # Use persisted attendances for rendering (no virtual absents necessary)
        attendances_list = list(attendances_qs)

    # Sort attendances_list by date desc, then time_in (None last)
    def _attendance_sort_key(a):
        time_in = a.time_in if getattr(a, 'time_in', None) is not None else (datetime.min.time())
        return (a.date, time_in)

    attendances_list.sort(key=_attendance_sort_key, reverse=True)

    # Group attendances by week
    from collections import OrderedDict

    weeks_dict = OrderedDict()

    for attendance in attendances_list:
        # Get ISO week number (year, week number, weekday)
        iso_calendar = attendance.date.isocalendar()
        week_key = (iso_calendar[0], iso_calendar[1])  # (year, week_number)
        
        # Calculate week start (Monday) and end (Sunday) dates
        days_since_monday = attendance.date.weekday()  # 0 = Monday, 6 = Sunday
        week_start = attendance.date - timedelta(days=days_since_monday)
        week_end = week_start + timedelta(days=6)
        
        # Format week label
        week_label = f"Week {iso_calendar[1]}, {iso_calendar[0]}"
        week_range = f"{week_start.strftime('%b %d')} - {week_end.strftime('%b %d, %Y')}"
        
        if week_key not in weeks_dict:
            weeks_dict[week_key] = {
                'label': week_label,
                'range': week_range,
                'year': iso_calendar[0],
                'week_number': iso_calendar[1],
                'start_date': week_start,
                'end_date': week_end,
                'attendances': []
            }
        
        # Format time-in and time-out
        time_in_str = None
        if attendance.time_in:
            time_in_str = attendance.time_in.strftime('%I:%M %p')
        elif attendance.time:
            time_in_str = attendance.time.strftime('%I:%M %p')
        
        time_out_str = None
        if attendance.time_out:
            time_out_str = attendance.time_out.strftime('%I:%M %p')
        
        weeks_dict[week_key]['attendances'].append({
            'attendance': attendance,
            'time_in_formatted': time_in_str,
            'time_out_formatted': time_out_str,
        })
    
    # Convert to list for template (most recent weeks first)
    weeks_list = list(weeks_dict.values())
    
    # Get subjects for filter dropdown
    student_subjects = StudentSubject.objects.filter(
        student=student
    ).select_related('subject').order_by('subject__code')
    
    # Convert subject_id to int for template comparison
    selected_subject_id_int = None
    if subject_id:
        try:
            selected_subject_id_int = int(subject_id)
        except (ValueError, TypeError):
            pass
    
    # Calculate top 10 students with most absences in the same section (classmates)
    # Filter by students in the same section enrolled in the same subjects
    top_absences_by_section = []
    if student.section:
        # Get all subjects the current student is enrolled in
        student_subject_ids = StudentSubject.objects.filter(student=student).values_list('subject_id', flat=True)
        
        # Get classmates in the same section enrolled in any of the same subjects
        classmate_ids = StudentSubject.objects.filter(
            subject_id__in=student_subject_ids,
            student__section=student.section
        ).values_list('student_id', flat=True).distinct()
        
        # Count absences for each classmate
        absence_filter = Q(
            student_id__in=classmate_ids,
            status='ABSENT'
        )
        
        # Apply subject filter if selected
        if subject_id:
            try:
                absence_filter &= Q(subject_id=int(subject_id))
            except (ValueError, TypeError):
                pass
        
        # Apply date range filter if selected
        if date_from:
            try:
                absence_filter &= Q(date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
            except (ValueError, TypeError):
                pass
        
        if date_to:
            try:
                absence_filter &= Q(date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
            except (ValueError, TypeError):
                pass
        
        absence_counts = Attendance.objects.filter(
            absence_filter
        ).values('student').annotate(
            absence_count=Count('id')
        ).order_by('-absence_count')[:10]
        
        # Get student details for top 10
        for item in absence_counts:
            try:
                classmate = Student.objects.get(id=item['student'])
                top_absences_by_section.append({
                    'student': classmate,
                    'absence_count': item['absence_count']
                })
            except Student.DoesNotExist:
                pass

    # Get classmates with birthdays today
    today = datetime.now().date()
    birthday_classmates = []
    if student.section:
        # Get all classmates in the same section
        classmate_ids = StudentSubject.objects.filter(
            student__section=student.section
        ).values_list('student_id', flat=True).distinct()

        # Find classmates with birthdays today (same month and day)
        classmates = Student.objects.filter(
            id__in=classmate_ids,
            birthday__isnull=False
        ).exclude(id=student.id)

        for classmate in classmates:
            if classmate.birthday:
                # Check if birthday month and day match today
                if classmate.birthday.month == today.month and classmate.birthday.day == today.day:
                    # Get shared subjects between current student and classmate
                    current_student_subjects = StudentSubject.objects.filter(
                        student=student
                    ).values_list('subject_id', flat=True)

                    classmate_subjects = StudentSubject.objects.filter(
                        student=classmate,
                        subject_id__in=current_student_subjects
                    ).select_related('subject')

                    shared_subjects = [cs.subject for cs in classmate_subjects]

                    # Calculate age
                    age = today.year - classmate.birthday.year
                    if (today.month, today.day) < (classmate.birthday.month, classmate.birthday.day):
                        age -= 1

                    birthday_classmates.append({
                        'student': classmate,
                        'age': age,
                        'shared_subjects': shared_subjects
                    })

    context = {
        'student': student,
        'weeks': weeks_list,
        'subjects': [ss.subject for ss in student_subjects],
        'selected_subject_id': subject_id,
        'selected_subject_id_int': selected_subject_id_int,
        'date_from': date_from,
        'date_to': date_to,
        'top_absences_by_section': top_absences_by_section,
        'need_birthday_update': not student.birthday,
        'birthday_classmates': birthday_classmates,
        'birthday_message_count': BirthdayMessage.objects.filter(to_student=student).count(),
    }
    return render(request, 'attendance/student_history.html', context)


@login_required
def student_answer_statistics(request):
    """Student quiz answer statistics view showing quiz history with correct/wrong answers"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Get filter parameters
    subject_id = request.GET.get('subject_id', '')
    folder_id = request.GET.get('folder_id', '')
    
    # Get all game sessions (quiz answers) for this student
    game_sessions = GameSession.objects.filter(
        student=student
    ).select_related('question', 'subject', 'question__folder').order_by('-answered_at')
    
    # Filter by subject if provided
    if subject_id:
        try:
            game_sessions = game_sessions.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    # Filter by folder if provided
    if folder_id:
        try:
            game_sessions = game_sessions.filter(question__folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    # Calculate overall statistics
    total_answered = game_sessions.count()
    total_correct = game_sessions.filter(is_correct=True).count()
    total_wrong = game_sessions.filter(is_correct=False).count()
    
    # Calculate accuracy percentage
    accuracy_percent = 0
    if total_answered > 0:
        accuracy_percent = round((total_correct / total_answered) * 100, 1)
    
    # Get statistics by subject
    subject_stats = game_sessions.values('subject__code', 'subject__name', 'subject_id').annotate(
        total=Count('id'),
        correct=Count('id', filter=Q(is_correct=True)),
        wrong=Count('id', filter=Q(is_correct=False))
    ).order_by('-total')
    
    # Calculate accuracy for each subject
    for stat in subject_stats:
        if stat['total'] > 0:
            stat['accuracy'] = round((stat['correct'] / stat['total']) * 100, 1)
        else:
            stat['accuracy'] = 0
    
    # Get statistics by folder
    folder_stats = game_sessions.filter(
        question__folder__isnull=False
    ).values(
        'question__folder__name',
        'question__folder_id',
        'subject__code'
    ).annotate(
        total=Count('id'),
        correct=Count('id', filter=Q(is_correct=True)),
        wrong=Count('id', filter=Q(is_correct=False))
    ).order_by('subject__code', 'question__folder__name')
    
    # Calculate accuracy for each folder
    for stat in folder_stats:
        if stat['total'] > 0:
            stat['accuracy'] = round((stat['correct'] / stat['total']) * 100, 1)
        else:
            stat['accuracy'] = 0
    
    # Get quiz attempts with highest scores
    quiz_attempts = QuizAttempt.objects.filter(
        student=student
    ).select_related('folder', 'subject').order_by('-last_attempt_at')
    
    # Filter quiz attempts by subject if provided
    if subject_id:
        try:
            quiz_attempts = quiz_attempts.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    # Filter quiz attempts by folder if provided
    if folder_id:
        try:
            quiz_attempts = quiz_attempts.filter(folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    # Get all subjects the student has answered questions for
    student_subjects = Subject.objects.filter(
        id__in=game_sessions.values_list('subject_id', flat=True).distinct()
    ).order_by('code')
    
    # Get all folders the student has answered questions for
    student_folders = QuestionFolder.objects.filter(
        id__in=game_sessions.filter(question__folder__isnull=False).values_list('question__folder_id', flat=True).distinct()
    ).select_related('subject').order_by('subject__code', 'name')
    
    # Convert selected IDs to int for template comparison
    selected_subject_id_int = None
    if subject_id:
        try:
            selected_subject_id_int = int(subject_id)
        except (ValueError, TypeError):
            pass
    
    selected_folder_id_int = None
    if folder_id:
        try:
            selected_folder_id_int = int(folder_id)
        except (ValueError, TypeError):
            pass
    
    # Get top students leaderboard (by highest scores) - one entry per student
    top_students_query = QuizAttempt.objects.all()
    
    # Apply same filters for leaderboard
    if subject_id:
        try:
            top_students_query = top_students_query.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    if folder_id:
        try:
            top_students_query = top_students_query.filter(folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    # Get unique students with their best scores
    top_students_data = top_students_query.values('student_id', 'student__name').annotate(
        best_score=Max('highest_score'),
        best_correct=Max('correct_answers')
    ).order_by('-best_score', '-best_correct')[:10]
    
    # Build list with full student objects
    top_students = []
    for item in top_students_data:
        try:
            student_obj = Student.objects.get(id=item['student_id'])
            # Get the attempt with the best score for this student
            best_attempt = top_students_query.filter(
                student_id=item['student_id'],
                highest_score=item['best_score']
            ).select_related('subject', 'folder').first()
            
            if best_attempt:
                top_students.append({
                    'student': student_obj,
                    'subject': best_attempt.subject,
                    'folder': best_attempt.folder,
                    'highest_score': item['best_score'],
                    'correct_answers': item['best_correct']
                })
        except Student.DoesNotExist:
            pass
    
    # Get fastest correct answers - prioritize students with more correct answers and better accuracy
    fastest_answers_query = GameSession.objects.filter(
        is_correct=True,
        time_taken_seconds__gt=0  # Only answers with recorded time
    )
    
    # Apply filters to fastest answers
    if subject_id:
        try:
            fastest_answers_query = fastest_answers_query.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    if folder_id:
        try:
            fastest_answers_query = fastest_answers_query.filter(question__folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    # Get each student's average speed and correct count for ranking
    # Prioritize students with high correct count first, then speed
    fastest_by_student = fastest_answers_query.values('student_id').annotate(
        avg_time=Avg('time_taken_seconds'),
        correct_count=Count('id'),
        fastest_time=Min('time_taken_seconds')
    ).filter(correct_count__gte=20).order_by('-correct_count', 'avg_time')[:10]  # Require at least 20 correct answers, sort by count first
    
    # Build list with full details
    fastest_answers = []
    for item in fastest_by_student:
        try:
            student_obj = Student.objects.get(id=item['student_id'])
            # Get the actual fastest answer for display
            answer = fastest_answers_query.filter(
                student_id=item['student_id'],
                time_taken_seconds=item['fastest_time']
            ).select_related('question', 'subject').first()
            
            if answer:
                # Create a display object with the student's stats
                answer.avg_time = item['avg_time']
                answer.correct_count = item['correct_count']
                fastest_answers.append(answer)
        except Exception:
            pass
    
    # Get students with most correct answers - unique students only
    most_correct_query = GameSession.objects.filter(is_correct=True)
    
    # Apply filters
    if subject_id:
        try:
            most_correct_query = most_correct_query.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    if folder_id:
        try:
            most_correct_query = most_correct_query.filter(question__folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    most_correct_students = most_correct_query.values('student__name', 'student_id').annotate(
        correct_count=Count('id')
    ).order_by('-correct_count')[:10]
    
    # Enrich with student objects
    most_correct_list = []
    for item in most_correct_students:
        try:
            student_obj = Student.objects.get(id=item['student_id'])
            most_correct_list.append({
                'student': student_obj,
                'correct_count': item['correct_count']
            })
        except Student.DoesNotExist:
            pass
    
    # Get students with most quiz attempts - unique students
    most_attempts_query = QuizAttempt.objects.all()
    
    # Apply filters
    if subject_id:
        try:
            most_attempts_query = most_attempts_query.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    if folder_id:
        try:
            most_attempts_query = most_attempts_query.filter(folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    most_attempts_students = most_attempts_query.values('student__name', 'student_id').annotate(
        total_attempts=Sum('attempt_count')
    ).order_by('-total_attempts')[:10]
    
    # Enrich with student objects
    most_attempts_list = []
    for item in most_attempts_students:
        try:
            student_obj = Student.objects.get(id=item['student_id'])
            most_attempts_list.append({
                'student': student_obj,
                'total_attempts': item['total_attempts']
            })
        except Student.DoesNotExist:
            pass
    
    # Paginate game sessions
    from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
    
    paginator = Paginator(game_sessions, 25)  # Show 25 answers per page
    page = request.GET.get('page')
    
    try:
        sessions_page = paginator.page(page)
    except PageNotAnInteger:
        sessions_page = paginator.page(1)
    except EmptyPage:
        sessions_page = paginator.page(paginator.num_pages)
    
    context = {
        'student': student,
        'game_sessions': sessions_page,
        'total_answered': total_answered,
        'total_correct': total_correct,
        'total_wrong': total_wrong,
        'accuracy_percent': accuracy_percent,
        'subject_stats': subject_stats,
        'folder_stats': folder_stats,
        'quiz_attempts': quiz_attempts,
        'subjects': student_subjects,
        'folders': student_folders,
        'selected_subject_id': subject_id,
        'selected_subject_id_int': selected_subject_id_int,
        'selected_folder_id': folder_id,
        'selected_folder_id_int': selected_folder_id_int,
        'top_students': top_students,
        'fastest_answers': fastest_answers,
        'most_correct_students': most_correct_list,
        'most_attempts_students': most_attempts_list,
    }
    return render(request, 'attendance/student_answer_statistics.html', context)


@login_required
def quiz_attempt_detail(request, attempt_id):
    """Show detailed results for a specific quiz attempt"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Get the quiz attempt
    try:
        quiz_attempt = QuizAttempt.objects.select_related('folder', 'subject').get(
            id=attempt_id,
            student=student
        )
    except QuizAttempt.DoesNotExist:
        messages.error(request, "Quiz attempt not found.")
        return redirect('student_answer_statistics')
    
    # Get all game sessions (answers) for this quiz attempt
    # We need to find answers that match this subject and folder
    game_sessions_query = GameSession.objects.filter(
        student=student,
        subject=quiz_attempt.subject
    ).select_related('question', 'question__folder')
    
    # Filter by folder if the quiz attempt has a folder
    if quiz_attempt.folder:
        game_sessions_query = game_sessions_query.filter(question__folder=quiz_attempt.folder)
    
    # Get all the answers ordered by question ID and answered time
    game_sessions = game_sessions_query.order_by('question__id', 'answered_at')
    
    # Group answers by question to show all attempts for each question
    from collections import defaultdict
    questions_data = defaultdict(list)
    
    for session in game_sessions:
        questions_data[session.question.id].append({
            'session': session,
            'is_correct': session.is_correct,
            'answered_at': session.answered_at,
            'time_taken': session.time_taken_seconds,
        })
    
    # Build a list of questions with their answer history
    questions_with_answers = []
    for question_id, sessions in questions_data.items():
        # Get the question
        question = sessions[0]['session'].question
        
        # Check if the student got this question correct in any attempt
        has_correct = any(s['is_correct'] for s in sessions)
        
        # Get the most recent answer
        latest_session = max(sessions, key=lambda s: s['answered_at'])
        
        questions_with_answers.append({
            'question': question,
            'sessions': sessions,
            'has_correct': has_correct,
            'latest_is_correct': latest_session['is_correct'],
            'attempt_count': len(sessions),
        })
    
    # Sort by question ID
    questions_with_answers.sort(key=lambda x: x['question'].id)
    
    # Calculate wrong answers
    wrong_answers = quiz_attempt.total_questions_answered - quiz_attempt.correct_answers
    
    context = {
        'student': student,
        'quiz_attempt': quiz_attempt,
        'questions_with_answers': questions_with_answers,
        'total_questions': len(questions_with_answers),
        'wrong_answers': wrong_answers,
    }
    
    return render(request, 'attendance/quiz_attempt_detail.html', context)


def _send_enrollment_approval_email(enrollment_request, approver_user, notes='', silent=False):
    """
    Helper function to send enrollment approval email notification.
    
    Args:
        enrollment_request: EnrollmentRequest instance
        approver_user: User who approved the request
        notes: Optional notes from approver
        silent: If True, don't print to terminal (default: False)
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    try:
        settings = SystemSettings.get_settings()
        if not settings.email_notifications_enabled:
            return False
        
        # Determine who approved (adviser or admin)
        approver_name = "Administrator"
        if hasattr(approver_user, 'adviser_profile'):
            approver_name = approver_user.adviser_profile.name
        elif approver_user.get_full_name():
            approver_name = approver_user.get_full_name()
        elif approver_user.username:
            approver_name = approver_user.username
        
        # Determine if it's an adviser or admin
        is_adviser = hasattr(approver_user, 'adviser_profile')
        approver_type = "adviser" if is_adviser else "administrator"
        
        # Create email subject and message
        email_subject = f"Enrollment Approved: {enrollment_request.subject.code} - {enrollment_request.subject.name}"
        email_message = f"""Dear {enrollment_request.student.name},

The {approver_type} approved your subject enrollment.

Subject Details:
- Subject Code: {enrollment_request.subject.code}
- Subject Name: {enrollment_request.subject.name}
- Academic Year: {enrollment_request.academic_year}
- Semester: {enrollment_request.semester}
- Approved by: {approver_name}
"""
        if notes:
            email_message += f"\nNotes: {notes}\n"
        
        email_message += f"""
You are now enrolled in this subject. Please check your student dashboard for more details.

Best regards,
Attendance Management System
"""
        
        # Send email
        send_attendance_email(
            student=enrollment_request.student,
            email_to=enrollment_request.student.email,
            subject=email_subject,
            message_body=email_message,
            email_type='CUSTOM',
            silent=silent  # Control terminal output
        )
        return True
    except Exception as e:
        # Log error but don't fail the approval process
        logger.error(f"Failed to send enrollment approval email: {str(e)}")
        return False

# Adviser Enrollment Confirmation
@login_required
def adviser_enrollment_requests(request):
    """Adviser view to see and approve/reject enrollment requests"""
    # Get filter parameters
    academic_year = request.GET.get('academic_year', '')
    semester = request.GET.get('semester', '')
    student_search = request.GET.get('student_search', '').strip()
    instructor_filter = request.GET.get('instructor_filter', '').strip()
    
    # Start with all pending enrollment requests
    # If user is staff/superuser, show all. Otherwise, show requests for their assigned students
    if request.user.is_staff or request.user.is_superuser:
        # Staff/superuser can see all pending requests
        enrollment_requests = EnrollmentRequest.objects.filter(
            status='PENDING'
        ).select_related('student', 'subject').order_by('-requested_at')
    else:
        # Regular users (advisers): show requests for their assigned students OR subjects under their scope
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            # Accessible if: student's adviser is this adviser OR subject's instructor/adviser is this adviser
            enrollment_requests = EnrollmentRequest.objects.filter(
                status='PENDING'
            ).filter(
                Q(student__adviser=adviser) |
                Q(subject__instructor__adviser=adviser) |
                Q(subject__adviser=adviser)
            ).select_related('student', 'subject', 'subject__instructor', 'subject__instructor__adviser').order_by('-requested_at')
        else:
            enrollment_requests = EnrollmentRequest.objects.none()
    
    # Apply additional filters
    if academic_year:
        enrollment_requests = enrollment_requests.filter(academic_year=academic_year)
    if semester:
        enrollment_requests = enrollment_requests.filter(semester=semester)
    if student_search:
        enrollment_requests = enrollment_requests.filter(
            Q(student__name__icontains=student_search) |
            Q(student__student_id__icontains=student_search) |
            Q(subject__code__icontains=student_search) |
            Q(subject__name__icontains=student_search)
        )
    if instructor_filter:
        try:
            instructor_id = int(instructor_filter)
            enrollment_requests = enrollment_requests.filter(subject__instructor_id=instructor_id)
        except (ValueError, TypeError):
            enrollment_requests = enrollment_requests.filter(subject__instructor__name__icontains=instructor_filter)
    
    # Handle approve/reject actions
    if request.method == 'POST':
        action = request.POST.get('action')
        
        # Handle bulk approval
        if action == 'bulk_approve':
            selected_ids = request.POST.getlist('selected_requests')
            bulk_notes = request.POST.get('bulk_notes', '').strip()
            
            # Debug logging
            print(f"\n[BULK APPROVE DEBUG] Received {len(selected_ids)} request IDs: {selected_ids}")
            
            if not selected_ids:
                messages.warning(request, "Please select at least one enrollment request to approve.")
                return redirect('adviser_enrollment_requests')
            
            # Get accessible enrollment requests based on user role
            if request.user.is_staff or request.user.is_superuser:
                accessible_requests = EnrollmentRequest.objects.filter(
                    id__in=selected_ids,
                    status='PENDING'
                )
                print(f"[BULK APPROVE DEBUG] Staff/Superuser - Found {accessible_requests.count()} pending requests")
            else:
                if hasattr(request.user, 'adviser_profile'):
                    adviser = request.user.adviser_profile
                    accessible_requests = EnrollmentRequest.objects.filter(
                        id__in=selected_ids,
                        status='PENDING'
                    ).filter(
                        Q(student__adviser=adviser) |
                        Q(subject__instructor__adviser=adviser) |
                        Q(subject__adviser=adviser)
                    ).select_related('student', 'subject', 'subject__instructor', 'subject__instructor__adviser')
                    print(f"[BULK APPROVE DEBUG] Adviser '{adviser.name}' - Found {accessible_requests.count()} pending requests")
                else:
                    accessible_requests = EnrollmentRequest.objects.none()
                    print(f"[BULK APPROVE DEBUG] No adviser profile found")
            
            approved_count = 0
            failed_count = 0
            email_sent_count = 0
            email_failed_count = 0
            total_requests = accessible_requests.count()
            
            # Check if no accessible requests were found
            if total_requests == 0:
                messages.warning(request, "No pending enrollment requests found to approve. The selected requests may have already been processed.")
                return redirect('adviser_enrollment_requests')
            
            # Print bulk approval header
            print(f"\n{'='*70}")
            print(f"BULK ENROLLMENT APPROVAL - Processing {total_requests} request(s)")
            print(f"{'='*70}\n")
            
            for idx, enrollment_request in enumerate(accessible_requests, 1):
                try:
                    print(f"[{idx}/{total_requests}] Processing: {enrollment_request.student.name} - {enrollment_request.subject.code}")
                    
                    # Validate access for non-staff users
                    # Allow approval if the student is assigned to this adviser OR
                    # the subject belongs to/instructor under this adviser
                    if not (request.user.is_staff or request.user.is_superuser):
                        if hasattr(request.user, 'adviser_profile'):
                            adviser = request.user.adviser_profile
                            subject = enrollment_request.subject
                            student_ok = enrollment_request.student.adviser == adviser
                            subject_ok = (
                                (subject.instructor and subject.instructor.adviser == adviser) or
                                (subject.adviser == adviser)
                            )
                            if not (student_ok or subject_ok):
                                print(f"  ✗ Error: Request not under adviser {adviser.name}'s scope")
                                failed_count += 1
                                continue
                    
                    # Create the actual enrollment
                    StudentSubject.objects.get_or_create(
                        student=enrollment_request.student,
                        subject=enrollment_request.subject,
                        academic_year=enrollment_request.academic_year,
                        semester=enrollment_request.semester,
                    )
                    
                    # Update request status
                    enrollment_request.status = 'APPROVED'
                    enrollment_request.reviewed_at = timezone.now()
                    enrollment_request.reviewed_by = request.user
                    enrollment_request.notes = bulk_notes
                    enrollment_request.save()
                    
                    print(f"  ✓ Enrollment created successfully")
                    
                    # Send email notification to student (show progress in terminal)
                    print(f"  → Sending email notification to {enrollment_request.student.email}...")
                    email_sent = _send_enrollment_approval_email(
                        enrollment_request, 
                        request.user, 
                        bulk_notes, 
                        silent=False  # Show email sending process
                    )
                    
                    if email_sent:
                        email_sent_count += 1
                        print(f"  ✓ Email sent successfully\n")
                    else:
                        email_failed_count += 1
                        print(f"  ⚠ Email notification disabled or failed\n")
                    
                    approved_count += 1
                except Exception as e:
                    logger.error(f"Failed to approve enrollment request {enrollment_request.id}: {str(e)}")
                    print(f"  ✗ Error: {str(e)}\n")
                    failed_count += 1
            
            # Print summary
            print(f"{'='*70}")
            print(f"BULK APPROVAL SUMMARY")
            print(f"{'='*70}")
            print(f"Total Processed: {total_requests}")
            print(f"Approved: {approved_count}")
            print(f"Failed: {failed_count}")
            print(f"Emails Sent: {email_sent_count}")
            print(f"Emails Failed: {email_failed_count}")
            print(f"{'='*70}\n")
            
            if approved_count > 0:
                messages.success(request, f"Successfully approved {approved_count} enrollment request(s).")
            if failed_count > 0:
                messages.warning(request, f"Failed to approve {failed_count} enrollment request(s).")
            
            return redirect('adviser_enrollment_requests')
        
        # Handle single approve/reject
        request_id = request.POST.get('request_id')
        notes = request.POST.get('notes', '').strip()
        
        try:
            # For POST, allow staff/superuser to approve any, or match by adviser for regular users
            if request.user.is_staff or request.user.is_superuser:
                enrollment_request = EnrollmentRequest.objects.get(
                    id=request_id,
                    status='PENDING'
                )
            else:
                # For regular users (advisers), allow if student's adviser matches OR subject is under their scope
                if hasattr(request.user, 'adviser_profile'):
                    adviser = request.user.adviser_profile
                    enrollment_request = EnrollmentRequest.objects.filter(
                        id=request_id,
                        status='PENDING'
                    ).filter(
                        Q(student__adviser=adviser) |
                        Q(subject__instructor__adviser=adviser) |
                        Q(subject__adviser=adviser)
                    ).select_related('student', 'subject', 'subject__instructor', 'subject__instructor__adviser').first()
                else:
                    enrollment_request = None
                
                if not enrollment_request:
                    raise EnrollmentRequest.DoesNotExist("Enrollment request not found or access denied.")
            
            if action == 'approve':
                
                # Create the actual enrollment
                # Create the actual enrollment
                StudentSubject.objects.get_or_create(
                    student=enrollment_request.student,
                    subject=enrollment_request.subject,
                    academic_year=enrollment_request.academic_year,
                    semester=enrollment_request.semester,
                )
                
                # Update request status
                enrollment_request.status = 'APPROVED'
                enrollment_request.reviewed_at = timezone.now()
                enrollment_request.reviewed_by = request.user
                enrollment_request.notes = notes
                enrollment_request.save()
                
                # Send email notification to student (silent for single approvals)
                _send_enrollment_approval_email(enrollment_request, request.user, notes, silent=True)
                
                messages.success(request, f"Approved enrollment: {enrollment_request.student.name} - {enrollment_request.subject.code}")
            
            elif action == 'reject':
                # Update request status
                enrollment_request.status = 'REJECTED'
                enrollment_request.reviewed_at = timezone.now()
                enrollment_request.reviewed_by = request.user
                enrollment_request.notes = notes
                enrollment_request.save()
                
                messages.success(request, f"Rejected enrollment: {enrollment_request.student.name} - {enrollment_request.subject.code}")
            
            return redirect('adviser_enrollment_requests')
        
        except EnrollmentRequest.DoesNotExist:
            messages.error(request, "Enrollment request not found or already processed.")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
    
    # Get unique academic years and semesters for filters
    academic_years = EnrollmentRequest.objects.values_list('academic_year', flat=True).distinct().order_by('-academic_year')
    semesters = EnrollmentRequest.objects.values_list('semester', flat=True).distinct().order_by('semester')
    
    # Get instructors for filter dropdown
    if request.user.is_staff or request.user.is_superuser:
        # Staff/superuser can see all instructors
        all_instructors = Instructor.objects.filter(is_active=True).order_by('name')
    else:
        # Regular users: show only instructors belonging to their adviser
        if hasattr(request.user, 'adviser_profile'):
            all_instructors = Instructor.objects.filter(
                is_active=True,
                adviser=request.user.adviser_profile
            ).order_by('name')
        else:
            all_instructors = Instructor.objects.none()
    
    # Get statistics - show all if staff, otherwise filtered by subject's instructor's adviser
    if request.user.is_staff or request.user.is_superuser:
        stats_base = EnrollmentRequest.objects.all()
    else:
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            stats_base = EnrollmentRequest.objects.filter(
                Q(student__adviser=adviser) |
                Q(subject__instructor__adviser=adviser) |
                Q(subject__adviser=adviser)
            )
        else:
            stats_base = EnrollmentRequest.objects.none()
    
    total_pending = enrollment_requests.count()
    approved_count = stats_base.filter(status='APPROVED').count()
    rejected_count = stats_base.filter(status='REJECTED').count()
    
    # Get total pending count (all requests, not filtered)
    total_all_pending = EnrollmentRequest.objects.filter(status='PENDING').count()
    
    adviser_name = request.user.adviser_profile.name if hasattr(request.user, 'adviser_profile') else (request.user.get_full_name() or request.user.username)
    context = {
        'enrollment_requests': enrollment_requests,
        'adviser_name': adviser_name,
        'academic_year': academic_year,
        'semester': semester,
        'student_search': student_search,
        'instructor_filter': instructor_filter,
        'academic_years': academic_years,
        'semesters': semesters,
        'all_instructors': all_instructors,
        'total_pending': total_pending,
        'total_all_pending': total_all_pending,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
        'is_staff': request.user.is_staff or request.user.is_superuser,
    }
    return render(request, 'attendance/adviser_enrollment_requests.html', context)

@login_required
def adviser_features_view(request):
    """Adviser features dashboard showing all available features and statistics"""
    
    # Get students assigned to this adviser
    if request.user.is_staff or request.user.is_superuser:
        # Staff/superuser can see all students
        assigned_students = Student.objects.all()
        enrollment_requests_base = EnrollmentRequest.objects.all()
        attendance_base = filter_current_year_attendance(Attendance.objects.all(), request)
        adviser_name = "All Advisers"
    else:
        # Regular users: match by adviser profile
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            assigned_students = Student.objects.filter(adviser=adviser)
            enrollment_requests_base = EnrollmentRequest.objects.filter(
                subject__instructor__adviser=adviser
            )
            adviser_name = adviser.name
        else:
            assigned_students = Student.objects.none()
            enrollment_requests_base = EnrollmentRequest.objects.none()
            adviser_name = request.user.get_full_name() or request.user.username
        attendance_base = filter_current_year_attendance(Attendance.objects.filter(
            student__in=assigned_students
        ), request)
    
    # Statistics
    total_students = assigned_students.count()
    pending_enrollments = enrollment_requests_base.filter(status='PENDING').count()
    approved_enrollments = enrollment_requests_base.filter(status='APPROVED').count()
    rejected_enrollments = enrollment_requests_base.filter(status='REJECTED').count()
    
    # Today's attendance statistics
    today = timezone.now().date()
    today_attendance = attendance_base.filter(date=today)
    present_today = today_attendance.filter(status='PRESENT').count()
    absent_today = today_attendance.filter(status='ABSENT').count()
    late_today = today_attendance.filter(status='LATE').count()
    
    # Recent enrollment requests (last 5)
    recent_requests = enrollment_requests_base.filter(status='PENDING').select_related('student', 'subject').order_by('-requested_at')[:5]
    
    # Recent attendance (last 10)
    recent_attendance = attendance_base.select_related('student', 'subject').order_by('-date', '-time_in', '-time')[:10]
    
    # For advisers: Only show subjects registered by instructors belonging to them
    # For staff/superuser: Show all subjects
    if request.user.is_staff or request.user.is_superuser:
        # Staff/superuser can see all subjects
        adviser_subjects = Subject.objects.all()
        # Get subjects where assigned students are enrolled
        student_subjects = StudentSubject.objects.filter(
            student__in=assigned_students
        ).select_related('subject', 'student').distinct()
        enrolled_students_count = StudentSubject.objects.values('student').distinct().count()
    else:
        # Regular users: match by adviser profile
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            # Only show subjects where instructor__adviser matches this adviser
            adviser_subjects = Subject.objects.filter(
                instructor__adviser=adviser
            ).distinct()
            # Get subjects where assigned students are enrolled AND subject is registered by adviser's instructor
            student_subjects = StudentSubject.objects.filter(
                student__in=assigned_students,
                subject__in=adviser_subjects
            ).select_related('subject', 'student').distinct()
            # Count distinct students enrolled in subjects registered by adviser's instructors
            enrolled_students_count = StudentSubject.objects.filter(
                subject__instructor__adviser=adviser
            ).values('student').distinct().count()
        else:
            adviser_subjects = Subject.objects.none()
            student_subjects = StudentSubject.objects.none()
            enrolled_students_count = 0
    
    # Subject-wise statistics - only for subjects registered by adviser's instructors
    subject_stats = {}
    for subject in adviser_subjects:
        # Get enrollments for this subject
        subject_enrollments = StudentSubject.objects.filter(subject=subject)
        enrolled_count = subject_enrollments.count()
        
        # Get today's attendance for this subject
        subject_attendance_today = today_attendance.filter(subject=subject)
        present_today_count = subject_attendance_today.filter(status='PRESENT').count()
        absent_today_count = subject_attendance_today.filter(status='ABSENT').count()
        late_today_count = subject_attendance_today.filter(status='LATE').count()
        
        subject_stats[subject.code] = {
            'subject': subject,
            'enrolled_count': enrolled_count,
            'present_today': present_today_count,
            'absent_today': absent_today_count,
            'late_today': late_today_count,
        }
    
    context = {
        'adviser_name': adviser_name,
        'total_students': total_students,
        'enrolled_students_count': enrolled_students_count,
        'pending_enrollments': pending_enrollments,
        'approved_enrollments': approved_enrollments,
        'rejected_enrollments': rejected_enrollments,
        'present_today': present_today,
        'absent_today': absent_today,
        'late_today': late_today,
        'recent_requests': recent_requests,
        'recent_attendance': recent_attendance,
        'subject_stats': list(subject_stats.values()),
        'is_staff': request.user.is_staff or request.user.is_superuser,
    }
    return render(request, 'attendance/adviser_features.html', context)

@login_required
def adviser_subjects_monitor(request):
    """Monitor all subjects registered by adviser's instructors with enrolled students"""
    
    # Get adviser information
    if request.user.is_staff or request.user.is_superuser:
        adviser_name = "All Advisers"
        # Staff/superuser can see all subjects
        subjects = Subject.objects.all().select_related('instructor', 'instructor__adviser', 'course').prefetch_related(
            'schedules', 'students__student'
        ).annotate(
            enrolled_count=Count('students', distinct=True)
        ).order_by('code')
    else:
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            adviser_name = adviser.name
            # Only show subjects where instructor__adviser matches this adviser
            subjects = Subject.objects.filter(
                instructor__adviser=adviser
            ).select_related('instructor', 'instructor__adviser', 'course').prefetch_related(
                'schedules', 'students__student'
            ).annotate(
                enrolled_count=Count('students', distinct=True)
            ).order_by('code')
        else:
            adviser_name = request.user.get_full_name() or request.user.username
            subjects = Subject.objects.none()
    
    # Search and filter functionality
    search_query = request.GET.get('search', '').strip()
    instructor_filter = request.GET.get('instructor', '').strip()
    
    if search_query:
        subjects = subjects.filter(
            Q(code__icontains=search_query) |
            Q(name__icontains=search_query)
        )
    
    if instructor_filter:
        subjects = subjects.filter(
            Q(instructor__name__icontains=instructor_filter) |
            Q(instructor__email__icontains=instructor_filter)
        )
    
    # Get unique instructors for filter dropdown
    if request.user.is_staff or request.user.is_superuser:
        instructors = Instructor.objects.filter(is_active=True).order_by('name')
    else:
        if hasattr(request.user, 'adviser_profile'):
            instructors = Instructor.objects.filter(
                is_active=True,
                adviser=request.user.adviser_profile
            ).order_by('name')
        else:
            instructors = Instructor.objects.none()
    
    # Get today's date for attendance stats
    today = timezone.now().date()
    
    # Add attendance statistics for each subject
    subjects_with_stats = []
    for subject in subjects:
        # Get enrolled students
        enrolled_students = StudentSubject.objects.filter(subject=subject).select_related('student')
        
        # Get today's attendance for this subject
        today_attendance = filter_current_year_attendance(Attendance.objects.filter(
            subject=subject,
            date=today
        ), request)
        
        present_today = today_attendance.filter(status='PRESENT').count()
        absent_today = today_attendance.filter(status='ABSENT').count()
        late_today = today_attendance.filter(status='LATE').count()
        
        subjects_with_stats.append({
            'subject': subject,
            'enrolled_students': enrolled_students,
            'enrolled_count': subject.enrolled_count,
            'present_today': present_today,
            'absent_today': absent_today,
            'late_today': late_today,
        })
    
    context = {
        'adviser_name': adviser_name,
        'subjects_with_stats': subjects_with_stats,
        'search_query': search_query,
        'instructor_filter': instructor_filter,
        'instructors': instructors,
        'today': today,
        'is_staff': request.user.is_staff or request.user.is_superuser,
    }
    return render(request, 'attendance/adviser_subjects_monitor.html', context)

@login_required
def adviser_absent_students(request):
    """Show absent students across adviser's subjects"""
    # Determine adviser scope
    if request.user.is_staff or request.user.is_superuser:
        adviser_name = "All Advisers"
        subjects = Subject.objects.all()
    else:
        if hasattr(request.user, 'adviser_profile'):
            adviser = request.user.adviser_profile
            adviser_name = adviser.name
            subjects = Subject.objects.filter(instructor__adviser=adviser)
        else:
            adviser_name = request.user.get_full_name() or request.user.username
            subjects = Subject.objects.none()

    # Filters
    subject_id = request.GET.get('subject_id', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    student_q = request.GET.get('student_q', '').strip()

    # Base queryset: absences in adviser's subjects
    absences_qs = filter_current_year_attendance(Attendance.objects.filter(status='ABSENT', subject__in=subjects).select_related('student', 'subject').prefetch_related('evidences'), request)

    if subject_id:
        try:
            absences_qs = absences_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass

    if date_from:
        try:
            absences_qs = absences_qs.filter(date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
        except Exception:
            pass

    if date_to:
        try:
            absences_qs = absences_qs.filter(date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
        except Exception:
            pass

    if student_q:
        absences_qs = absences_qs.filter(
            Q(student__name__icontains=student_q) |
            Q(student__student_id__icontains=student_q) |
            Q(student__email__icontains=student_q)
        )

    # Annotate with evidence count and order: evidence first, then by date
    from django.db.models import Count, Case, When, IntegerField
    absences_qs = absences_qs.annotate(
        evidence_count=Count('evidences'),
        has_evidence=Case(
            When(evidence_count__gt=0, then=1),
            default=0,
            output_field=IntegerField()
        )
    ).order_by('-has_evidence', '-date', '-time')

    # Calculate top absent students (students with most absences)
    # Use the same filtered subjects but count across all dates (or filtered date range)
    top_absent_queryset = filter_current_year_attendance(Attendance.objects.filter(status='ABSENT', subject__in=subjects), request)
    
    # Apply date filters to top absent students if present
    if date_from:
        try:
            top_absent_queryset = top_absent_queryset.filter(date__gte=datetime.strptime(date_from, '%Y-%m-%d').date())
        except Exception:
            pass
    
    if date_to:
        try:
            top_absent_queryset = top_absent_queryset.filter(date__lte=datetime.strptime(date_to, '%Y-%m-%d').date())
        except Exception:
            pass
    
    # Apply subject filter if present
    if subject_id:
        try:
            top_absent_queryset = top_absent_queryset.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    # Group by student and count absences, get top 10
    top_absent_students = top_absent_queryset.values(
        'student__id', 
        'student__name', 
        'student__student_id', 
        'student__email'
    ).annotate(
        total_absences=Count('id')
    ).order_by('-total_absences')[:10]

    # Pagination
    paginator = Paginator(absences_qs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Subjects list for filter dropdown
    subjects_list = subjects.order_by('code')

    # Today (Manila) for enabling same-day overrides in UI
    today_manila = get_manila_now().date()

    context = {
        'adviser_name': adviser_name,
        'absences': page_obj,
        'subjects': subjects_list,
        'subject_id': subject_id,
        'date_from': date_from,
        'date_to': date_to,
        'student_q': student_q,
        'is_staff': request.user.is_staff or request.user.is_superuser,
        'top_absent_students': top_absent_students,
        'today': today_manila,
    }
    return render(request, 'attendance/adviser_absent_students.html', context)

@login_required
@require_http_methods(["POST"])
def adviser_mark_absences_present(request):
    """Mark students present, excluding those who already timed in during active class time.

    - Limits scope to adviser's subjects unless staff/superuser.
    - Marks ALL students as PRESENT EXCEPT those who have already timed in (who already attended).
    - If specific attendance IDs are selected, only those are updated.
    """
    # Determine allowed subjects for this user
    if request.user.is_staff or request.user.is_superuser:
        allowed_subjects = Subject.objects.all().values_list('id', flat=True)
    else:
        if hasattr(request.user, 'adviser_profile'):
            allowed_subjects = Subject.objects.filter(
                instructor__adviser=request.user.adviser_profile
            ).values_list('id', flat=True)
        else:
            allowed_subjects = Subject.objects.none().values_list('id', flat=True)

    # Collect selected attendance IDs
    raw_ids = request.POST.getlist('attendance_ids')
    try:
        selected_ids = [int(x) for x in raw_ids]
    except Exception:
        selected_ids = []

    today_manila = get_manila_now().date()
    allow_past = request.POST.get('allow_past') == '1'

    # Determine which records to update
    if selected_ids:
        # If specific IDs are selected, mark those present
        filter_kwargs = {
            'id__in': selected_ids,
            'subject_id__in': allowed_subjects,
        }
        if not allow_past:
            filter_kwargs['date'] = today_manila
        
        qs = Attendance.objects.filter(**filter_kwargs)
    else:
        # No selection: mark ALL students as PRESENT EXCEPT those who already timed in
        target_date = today_manila
        filter_kwargs = {
            'date': target_date,
            'subject_id__in': allowed_subjects,
            'time_in__isnull': True,  # Only students who have NOT timed in
        }
        qs = Attendance.objects.filter(**filter_kwargs)
        
        if not qs.exists():
            messages.warning(request, "No students without time-in records found for today.")
            return redirect(request.META.get('HTTP_REFERER') or reverse('adviser_absent_students'))

    updated_count = 0
    now_time = get_manila_now().time()
    with transaction.atomic():
        for att in qs.select_for_update():
            # Only update if not already present
            if att.status != 'PRESENT':
                att.status = 'PRESENT'
                # Set time_in for audit trail if not set; keep legacy time aligned if empty
                if not att.time_in:
                    att.time_in = now_time
                if not att.time:
                    att.time = att.time_in or now_time
                # Append a short note
                if allow_past:
                    note_suffix = f"Marked PRESENT override on {today_manila.isoformat()}"
                else:
                    note_suffix = f"Marked present by adviser on {today_manila.isoformat()}"
                att.notes = (att.notes + "\n" if att.notes else "") + note_suffix
                att.save(update_fields=['status', 'time_in', 'time', 'notes'])
                updated_count += 1

    if updated_count:
        if selected_ids:
            messages.success(request, f"Updated {updated_count} selected record(s) to PRESENT.")
        else:
            messages.success(request, f"Marked {updated_count} student(s) present (excluding those who already timed in).")
    else:
        if selected_ids:
            messages.info(request, "Selected records are already marked as PRESENT.")
        else:
            messages.info(request, "All students without time-in records are already marked PRESENT.")

    # Redirect back to listing, preserving simple filters if present
    return redirect(request.META.get('HTTP_REFERER') or reverse('adviser_absent_students'))


@login_required
def decline_attendance_evidence(request):
    """Decline evidence for an absence record.

    AJAX endpoint that marks evidence as declined by the adviser.
    Keeps the absence record as ABSENT.
    Students can resubmit new evidence after decline.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid request method'}, status=400)

    evidence_id = request.POST.get('evidence_id')

    if not evidence_id:
        return JsonResponse({'error': 'Evidence ID is required'}, status=400)

    try:
        evidence = AbsenceEvidence.objects.get(id=evidence_id)
    except AbsenceEvidence.DoesNotExist:
        return JsonResponse({'error': 'Evidence not found'}, status=404)

    # Check authorization - user must be adviser, staff, or superuser
    attendance = evidence.attendance
    user_allowed = False

    if request.user.is_staff or request.user.is_superuser:
        user_allowed = True
    elif hasattr(request.user, 'adviser_profile'):
        # Check if this adviser has access to the subject
        adviser = request.user.adviser_profile
        if Subject.objects.filter(
            id=attendance.subject_id,
            instructor__adviser=adviser
        ).exists():
            user_allowed = True

    if not user_allowed:
        return JsonResponse({'error': 'You do not have permission to decline this evidence'}, status=403)

    # Mark evidence as declined
    evidence.status = 'declined'
    evidence.declined_at = get_manila_now()
    evidence.declined_by = request.user
    evidence.save(update_fields=['status', 'declined_at', 'declined_by'])

    # Notify student by email (non-blocking best-effort)
    try:
        student = evidence.attendance.student
        student_email = getattr(student, 'email', None)
        if student_email:
            subject = f"Evidence Declined for absence on {evidence.attendance.date.strftime('%b %d, %Y')}"
            adviser_name = request.user.get_full_name() or request.user.username
            message_body = (
                f"Hello {student.name},\n\n"
                f"Your uploaded evidence file '{evidence.file.name}' for the absence on {evidence.attendance.date.strftime('%b %d, %Y')} (subject {evidence.attendance.subject.code}) has been declined by {adviser_name}.\n\n"
                "You may resubmit a new evidence file or provide an explanation via the student absences page.\n\n"
                "If you believe this was a mistake, please contact your adviser.\n\n"
                "Regards,\nSystem Attendance Team"
            )

            # Send email but don't fail the request if email sending fails
            try:
                send_attendance_email(student, student_email, subject, message_body, email_type='CUSTOM', silent=True)
            except Exception:
                logger.exception('Failed to send decline notification email to student %s', student_email)

    except Exception:
        logger.exception('Error while attempting to notify student about declined evidence')

    return JsonResponse({
        'success': True,
        'message': f'Evidence declined successfully. Student can resubmit new evidence.',
        'evidence_id': evidence_id,
        'status': evidence.status
    })


@login_required
def section_list(request):
    """List all sections"""
    sections = Section.objects.all().order_by('code')
    search_query = request.GET.get('search', '').strip()
    
    if search_query:
        sections = sections.filter(
            Q(code__icontains=search_query) |
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    context = {
        'sections': sections,
        'search_query': search_query,
    }
    return render(request, 'attendance/section_list.html', context)

@login_required
def section_add(request):
    """Add a new section"""
    if request.method == 'POST':
        try:
            code = request.POST.get('code', '').strip().upper()
            name = request.POST.get('name', '').strip()
            description = request.POST.get('description', '').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            if not code:
                messages.error(request, "Section code is required.")
                return redirect('section_add')
            
            if not name:
                name = f"Section {code}"
            
            # Check if section code already exists
            if Section.objects.filter(code=code).exists():
                messages.error(request, f"Section with code '{code}' already exists.")
                return redirect('section_add')
            
            section = Section.objects.create(
                code=code,
                name=name,
                description=description,
                is_active=is_active
            )
            messages.success(request, f"Section '{section.name}' added successfully!")
            return redirect('section_list')
        except Exception as e:
            messages.error(request, f"Error adding section: {str(e)}")
    
    return render(request, 'attendance/section_form.html', {'action': 'Add'})

@login_required
def section_edit(request, section_id):
    """Edit an existing section"""
    section = get_object_or_404(Section, id=section_id)
    
    if request.method == 'POST':
        try:
            code = request.POST.get('code', '').strip().upper()
            name = request.POST.get('name', '').strip()
            description = request.POST.get('description', '').strip()
            is_active = request.POST.get('is_active') == 'on'
            
            if not code:
                messages.error(request, "Section code is required.")
                return redirect('section_edit', section_id=section_id)
            
            if not name:
                name = f"Section {code}"
            
            # Check if section code already exists (excluding current section)
            if Section.objects.filter(code=code).exclude(id=section_id).exists():
                messages.error(request, f"Section with code '{code}' already exists.")
                return redirect('section_edit', section_id=section_id)
            
            section.code = code
            section.name = name
            section.description = description
            section.is_active = is_active
            section.save()
            
            messages.success(request, f"Section '{section.name}' updated successfully!")
            return redirect('section_list')
        except Exception as e:
            messages.error(request, f"Error updating section: {str(e)}")
    
    return render(request, 'attendance/section_form.html', {
        'section': section,
        'action': 'Edit'
    })

@login_required
def section_delete(request, section_id):
    """Delete a section"""
    if request.method == 'POST':
        section = get_object_or_404(Section, id=section_id)
        
        # Check if section has students
        student_count = section.students.count()
        if student_count > 0:
            messages.error(request, f"Cannot delete section '{section.name}' because it has {student_count} student(s) assigned. Please reassign students to another section first.")
            return redirect('section_list')
        
        try:
            section_name = section.name
            section.delete()
            messages.success(request, f"Section '{section_name}' deleted successfully!")
        except Exception as e:
            messages.error(request, f"Error deleting section: {str(e)}")
    
    return redirect('section_list')

# API Endpoints for Form Dropdowns
@login_required
def api_courses(request):
    """API endpoint to get courses for dropdowns"""
    try:
        # Match the logic from student_add and student_list views
        # Advisers have full access to all courses (same as student_add view)
        if request.user.is_superuser or request.user.is_staff:
            courses = Course.objects.filter(is_active=True).order_by('code')
        elif hasattr(request.user, 'adviser_profile'):
            # Advisers have full access to all courses and all advisers
            courses = Course.objects.filter(is_active=True).order_by('code')
        else:
            # For other users, use restrictive filtering
            accessible_courses = get_user_accessible_courses(request.user)
            courses = accessible_courses.order_by('code')
        
        courses_data = []
        for course in courses:
            courses_data.append({
                'id': course.id,
                'code': course.code,
                'name': course.name,
                'display': f"{course.code} - {course.name}"
            })
        
        username = getattr(request.user, 'username', 'unknown')
        logger.info(f"api_courses: Returning {len(courses_data)} courses for user {username}")
        return JsonResponse({'success': True, 'courses': courses_data})
    except Exception as e:
        username = getattr(request.user, 'username', 'unknown')
        logger.error(f"Error in api_courses for user {username}: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
def api_subjects(request):
    """Return list of subjects for dropdowns."""
    try:
        # Basic permission: show active subjects. More filtering can be added later.
        subjects = Subject.objects.filter(is_active=True).order_by('code')
        out = []
        for s in subjects:
            out.append({'id': s.id, 'code': s.code, 'name': s.name, 'display': f"{s.code} - {s.name}"})
        return JsonResponse({'success': True, 'subjects': out})
    except Exception as e:
        logger.error(f"Error in api_subjects: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def events_create_api(request):
    """
    Create a calendar event.

    - Supports JSON POST (application/json) for API clients.
    - Supports regular HTML form POST (multipart/form-data or application/x-www-form-urlencoded)
      for the calendar modal form.
    - Supports date ranges to create events for multiple consecutive days.
    Returns JSON with success flag and created id.
    """
    # Accept both JSON and regular form submissions
    if request.content_type and 'application/json' in request.content_type:
        try:
            data = json.loads(request.body.decode('utf-8') or '{}')
        except Exception:
            return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)
    else:
        data = request.POST

    title = (data.get('title') or '').strip()
    date_str = data.get('date')
    start_date_str = data.get('start_date')
    end_date_str = data.get('end_date')
    use_date_range = data.get('use_date_range') == 'true'
    start_time_str = data.get('start_time')
    end_time_str = data.get('end_time')
    event_type = data.get('type', 'event')
    description = data.get('description', '')
    subject_id = data.get('subject_id')
    section_id = data.get('section_id')

    if not title:
        return JsonResponse({'success': False, 'error': 'Title is required'}, status=400)
    
    # Determine date(s) to process
    dates_to_process = []
    
    if use_date_range and start_date_str and end_date_str:
        try:
            start_date_obj = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date_obj = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            
            if end_date_obj < start_date_obj:
                return JsonResponse({'success': False, 'error': 'End date must be after start date'}, status=400)
            
            # Generate all dates in the range
            current_date = start_date_obj
            while current_date <= end_date_obj:
                dates_to_process.append(current_date)
                current_date += timedelta(days=1)
                
        except Exception as e:
            return JsonResponse({'success': False, 'error': f'Invalid date range format: {str(e)}'}, status=400)
    elif date_str:
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
            dates_to_process.append(date_obj)
        except Exception:
            return JsonResponse({'success': False, 'error': 'Invalid date format, use YYYY-MM-DD'}, status=400)
    else:
        return JsonResponse({'success': False, 'error': 'Date or date range is required'}, status=400)

    # Helper to parse flexible time inputs (supports 24-hour and 12-hour AM/PM)
    def _parse_time(ts):
        if not ts:
            return None
        s = (ts or '').strip()
        if not s:
            return None
        try:
            # Detect AM/PM variants
            lower = s.lower()
            if 'am' in lower or 'pm' in lower:
                # Ensure space before AM/PM if missing (e.g., "4:00pm")
                if lower.endswith('am') or lower.endswith('pm'):
                    s = s[:-2].strip() + ' ' + s[-2:].upper()
                # Try with seconds then without
                try:
                    return datetime.strptime(s, '%I:%M:%S %p').time()
                except Exception:
                    return datetime.strptime(s, '%I:%M %p').time()
            # 24-hour formats
            try:
                return datetime.strptime(s, '%H:%M:%S').time()
            except Exception:
                return datetime.strptime(s, '%H:%M').time()
        except Exception:
            return None

    start_time = _parse_time(start_time_str)
    end_time = _parse_time(end_time_str)

    # Validate time range if both provided
    if start_time and end_time and start_time >= end_time:
        return JsonResponse({'success': False, 'error': 'Start time must be before end time'}, status=400)

    subject = None
    if subject_id:
        try:
            subject = Subject.objects.filter(id=subject_id).first()
        except Exception:
            subject = None

    section = None
    if section_id:
        try:
            section = Section.objects.filter(id=section_id).first()
        except Exception:
            section = None

    # Normalize title (collapse multiple spaces and trim)
    normalized_title = ' '.join(title.strip().split())
    if event_type == 'holiday' and not normalized_title:
        normalized_title = 'No Classes'

    # Process each date
    created_events = []
    updated_events = []
    
    try:
        for date_obj in dates_to_process:
            # Primary matching: avoid creating more than one event for the same
            # date/event_type/subject/section combination
            # Include time fields in matching to allow multiple sessions per day
            match_kwargs = {
                'date': date_obj,
                'event_type': event_type,
                'subject': subject,
                'section': section,
                'start_time': start_time,
                'end_time': end_time,
            }

            defaults = {
                'title': normalized_title,
                'description': description,
                'created_by': request.user,
                'start_time': start_time,
                'end_time': end_time,
            }

            # Use get_or_create which handles race conditions
            try:
                with transaction.atomic():
                    ev, created = CalendarEvent.objects.get_or_create(defaults=defaults, **match_kwargs)
                    if not created:
                        # Update mutable fields when same slot exists
                        changed = False
                        if ev.title != normalized_title:
                            ev.title = normalized_title
                            changed = True
                        if description and ev.description != description:
                            ev.description = description
                            changed = True
                        # start_time/end_time are part of match_kwargs; no change needed here
                        if changed:
                            ev.save(update_fields=['title', 'description'])
                            updated_events.append(ev)
                    elif created:
                        created_events.append(ev)
            except IntegrityError:
                ev = CalendarEvent.objects.filter(**match_kwargs).first()
                if ev:
                    updated_events.append(ev)
                created = False

            # Apply holiday attendances for this event
            if ev.event_type == 'holiday':
                try:
                    subjects_to_apply = [subject] if subject else Subject.objects.filter(is_active=True)
                    settings = get_cached_settings()
                    for subj in subjects_to_apply:
                        schedule = SubjectSchedule.objects.filter(subject=subj).filter(
                            Q(date=date_obj) | Q(day_of_week=date_obj.weekday())
                        ).first()

                        class_start = None
                        class_end = None
                        if schedule:
                            class_start = getattr(schedule, 'time_start', None)
                            class_end = getattr(schedule, 'time_end', None)
                        if not class_start:
                            class_start = subj.schedule_time_start
                        if not class_end:
                            class_end = subj.schedule_time_end
                        if not class_start:
                            class_start = getattr(settings, 'class_start_time', None)
                        if not class_end:
                            class_end = getattr(settings, 'class_end_time', None)

                        student_ids = StudentSubject.objects.filter(subject=subj).values_list('student_id', flat=True)
                        students = Student.objects.filter(id__in=student_ids)
                        
                        if section:
                            students = students.filter(section=section)

                        for stud in students:
                            try:
                                with transaction.atomic():
                                    attendance, created_att = Attendance.objects.select_for_update().get_or_create(
                                        student=stud,
                                        subject=subj,
                                        date=date_obj,
                                        defaults={'status': 'PRESENT', 'time_in': class_start, 'time_out': class_end, 'calendar_event': ev}
                                    )
                                    updated = False
                                    if not created_att:
                                        if attendance.time_in != class_start:
                                            attendance.time_in = class_start
                                            updated = True
                                        if attendance.time_out != class_end:
                                            attendance.time_out = class_end
                                            updated = True
                                        if attendance.status != 'PRESENT':
                                            attendance.status = 'PRESENT'
                                            updated = True
                                        if attendance.calendar_event_id != ev.id:
                                            attendance.calendar_event = ev
                                            updated = True
                                        if updated:
                                            attendance.save()
                            except Exception:
                                logger.exception('Failed to apply holiday attendance for student %s on %s', stud.id, date_obj)
                except Exception:
                    logger.exception('Failed to apply holiday attendance after creating CalendarEvent')

        # Generate response message
        total_created = len(created_events)
        total_updated = len(updated_events)
        
        if use_date_range:
            if total_created > 0:
                message = f"Created {total_created} event(s) from {dates_to_process[0].strftime('%Y-%m-%d')} to {dates_to_process[-1].strftime('%Y-%m-%d')}"
            else:
                message = f"Updated events from {dates_to_process[0].strftime('%Y-%m-%d')} to {dates_to_process[-1].strftime('%Y-%m-%d')}"
        else:
            if total_created > 0:
                message = f"Event '{normalized_title}' created for {dates_to_process[0].strftime('%Y-%m-%d')}"
            else:
                message = f"Event '{normalized_title}' updated for {dates_to_process[0].strftime('%Y-%m-%d')}"

        return JsonResponse({
            'success': True,
            'created': total_created,
            'updated': total_updated,
            'total': total_created + total_updated,
            'message': message
        })
    except Exception as e:
        logger.error(f"Failed to create CalendarEvent: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["GET"])
def events_list_api(request):
    """Return JSON list of calendar events visible to the user.

    To avoid confusing client displays with duplicate rows in the database,
    we group events by (date, type, subject, title) and return one representative
    record per group with a `count` and `ids` list so the client can show a
    single entry with duplicate information and optionally allow deletion of
    duplicates.
    """
    try:
        if request.user.is_superuser or request.user.is_staff:
            evs = CalendarEvent.objects.all().order_by('date', 'id')
        else:
            evs = CalendarEvent.objects.filter(created_by=request.user).order_by('date', 'id')
        
        groups = {}
        def normalize_title(title: str) -> str:
            return ' '.join((title or '').strip().split()).lower()

        def normalize_type(t: str) -> str:
            return (t or '').strip().lower()

        for e in evs:
            subject_id = e.subject.id if e.subject else None
            title_key = normalize_title(e.title)
            type_key = normalize_type(e.event_type)
            # Include time range in grouping to differentiate sessions
            start_key = e.start_time.strftime('%H:%M:%S') if e.start_time else ''
            end_key = e.end_time.strftime('%H:%M:%S') if e.end_time else ''
            key = (e.date, type_key, subject_id, title_key, start_key, end_key)
            k = f"{key[0] or ''}|{key[1] or ''}|{key[2] or ''}|{key[3] or ''}|{key[4]}|{key[5]}"

            if k not in groups:
                groups[k] = {
                    'id': e.id,
                    'title': e.title,
                    'date': e.date.strftime('%Y-%m-%d') if e.date else None,
                    'type': e.event_type,
                    'description': e.description or '',
                    'subject_id': subject_id,
                    'start_time': e.start_time.strftime('%I:%M %p') if e.start_time else None,
                    'end_time': e.end_time.strftime('%I:%M %p') if e.end_time else None,
                    'count': 1,
                    'ids': [e.id],
                }
            else:
                groups[k]['count'] += 1
                if e.id not in groups[k]['ids']:
                    groups[k]['ids'].append(e.id)

        out = list(groups.values())
        return JsonResponse({'success': True, 'events': out})
    except Exception as e:
        logger.error(f"Failed to list CalendarEvent: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
def calendar_events_view(request):
    """
    Simple HTML view to display calendar events in a table.

    This is meant for users who prefer a full-page view of events
    instead of the JavaScript-powered modal calendar.

    Staff/superusers can optionally filter events by adviser using ?adviser_id=<id>
    (this will show events *created* by the specified adviser user account).
    
    Users can also filter by section using ?section_id=<id>
    """
    adviser_id = request.GET.get('adviser_id')
    section_id = request.GET.get('section_id')
    qs = CalendarEvent.objects.select_related('subject', 'created_by', 'section')

    # Determine user's section if they are a student
    user_section = None
    if hasattr(request.user, 'student_profile'):
        user_section = request.user.student_profile.section

    if request.user.is_superuser or request.user.is_staff:
        # Staff/superusers can view all events or filter by adviser
        if adviser_id:
            try:
                adviser_obj = Adviser.objects.get(pk=adviser_id)
                if adviser_obj.user:
                    events = qs.filter(created_by=adviser_obj.user)
                else:
                    # Adviser has no linked user account — no events created by them
                    events = qs.none()
            except Adviser.DoesNotExist:
                messages.warning(request, 'Adviser not found; showing all events.')
                events = qs.all()
        else:
            events = qs.all()
        advisers = Adviser.objects.order_by('name').all()
    else:
        # Regular users see events they created
        events = qs.filter(created_by=request.user)
        advisers = None

    # Apply section filter
    if section_id:
        try:
            section_obj = Section.objects.get(pk=section_id)
            # Show events for the specific section AND global events (section=null)
            events = events.filter(Q(section=section_obj) | Q(section__isnull=True))
        except Section.DoesNotExist:
            messages.warning(request, 'Section not found; showing all events.')
    elif user_section:
        # For students, automatically filter by their section
        events = events.filter(Q(section=user_section) | Q(section__isnull=True))

    events = events.order_by('-date', 'start_time', 'id')

    selected_adviser_id = None
    if adviser_id and adviser_id.isdigit():
        selected_adviser_id = int(adviser_id)

    selected_section_id = None
    if section_id and section_id.isdigit():
        selected_section_id = int(section_id)

    # Get all sections for filter dropdown
    sections = Section.objects.filter(is_active=True).order_by('code')
    
    # Get all subjects for the edit modal
    subjects = Subject.objects.filter(is_active=True).order_by('code', 'name')

    context = {
        'events': events,
        'advisers': advisers,
        'selected_adviser_id': selected_adviser_id,
        'sections': sections,
        'subjects': subjects,
        'selected_section_id': selected_section_id,
        'user_section': user_section,
    }
    return render(request, 'attendance/calendar_events.html', context) 


@login_required
@user_passes_test(lambda u: u.is_staff or u.is_superuser)
def admin_features_view(request):
    """Admin features dashboard showing all available features and system-wide statistics"""
    
    # Get system-wide statistics
    total_students = Student.objects.count()
    total_subjects = Subject.objects.filter(is_active=True).count()
    total_advisers = Adviser.objects.count()
    total_instructors = Instructor.objects.filter(is_active=True).count()
    total_courses = Course.objects.filter(is_active=True).count()
    total_sections = Section.objects.filter(is_active=True).count()
    
    # Today's attendance statistics
    today = timezone.now().date()
    attendance_base = filter_current_year_attendance(Attendance.objects.filter(date=today), request)
    present_today = attendance_base.filter(status='PRESENT').count()
    absent_today = attendance_base.filter(status='ABSENT').count()
    late_today = attendance_base.filter(status='LATE').count()
    total_attendance_today = present_today + absent_today + late_today
    
    # Enrollment requests statistics
    pending_enrollments = EnrollmentRequest.objects.filter(status='PENDING').count()
    approved_enrollments = EnrollmentRequest.objects.filter(status='APPROVED').count()
    rejected_enrollments = EnrollmentRequest.objects.filter(status='REJECTED').count()
    
    # Recent activities
    recent_students = Student.objects.order_by('-created_at')[:5]
    recent_attendance = attendance_base.select_related('student', 'subject').order_by('-time_in', '-time')[:10]
    recent_enrollment_requests = EnrollmentRequest.objects.filter(status='PENDING').select_related('student', 'subject').order_by('-requested_at')[:5]
    
    # Email statistics
    total_emails_sent = EmailLog.objects.filter(status='sent').count()
    failed_emails = EmailLog.objects.filter(status='failed').count()
    
    # Question statistics
    total_questions = Question.objects.count()
    total_folders = QuestionFolder.objects.count()
    
    # Calendar events
    upcoming_events = CalendarEvent.objects.filter(date__gte=today).order_by('date')[:5]
    
    # System settings
    settings = SystemSettings.get_settings()
    
    context = {
        'total_students': total_students,
        'total_subjects': total_subjects,
        'total_advisers': total_advisers,
        'total_instructors': total_instructors,
        'total_courses': total_courses,
        'total_sections': total_sections,
        'present_today': present_today,
        'absent_today': absent_today,
        'late_today': late_today,
        'total_attendance_today': total_attendance_today,
        'pending_enrollments': pending_enrollments,
        'approved_enrollments': approved_enrollments,
        'rejected_enrollments': rejected_enrollments,
        'recent_students': recent_students,
        'recent_attendance': recent_attendance,
        'recent_enrollment_requests': recent_enrollment_requests,
        'total_emails_sent': total_emails_sent,
        'failed_emails': failed_emails,
        'total_questions': total_questions,
        'total_folders': total_folders,
        'upcoming_events': upcoming_events,
        'settings': settings,
        'current_academic_year': settings.current_academic_year,
    }
    return render(request, 'attendance/admin_features.html', context)


@login_required
@require_http_methods(["GET"])
def get_subject_sections_api(request, subject_id):
    """Get sections associated with a subject for auto-filling in event forms."""
    try:
        subject = Subject.objects.filter(id=subject_id).first()
        if not subject:
            return JsonResponse({'success': False, 'error': 'Subject not found'}, status=404)
        
        sections = subject.sections.filter(is_active=True).order_by('code').values('id', 'code', 'name')
        return JsonResponse({'success': True, 'sections': list(sections)})
    except Exception as e:
        logger.error(f"Failed to get sections for subject {subject_id}: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def events_update_api(request, event_id):
    """Update an existing calendar event."""
    try:
        ev = CalendarEvent.objects.filter(id=event_id).first()
        if not ev:
            return JsonResponse({'success': False, 'error': 'Event not found'}, status=404)
        
        # Parse request data
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception:
            data = {}
        
        title = data.get('title', '').strip()
        if not title:
            return JsonResponse({'success': False, 'error': 'Title is required'}, status=400)
        
        date_str = data.get('date', '').strip()
        if not date_str:
            return JsonResponse({'success': False, 'error': 'Date is required'}, status=400)
        
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        except Exception:
            return JsonResponse({'success': False, 'error': 'Invalid date format'}, status=400)
        
        event_type = data.get('event_type', 'event').strip().lower()
        if event_type not in ['holiday', 'event', 'other']:
            event_type = 'event'
        
        description = data.get('description', '').strip()
        
        subject_id = data.get('subject_id')
        section_id = data.get('section_id')
        start_time_str = data.get('start_time', '').strip()
        end_time_str = data.get('end_time', '').strip()

        # Parse times (supports 24h and 12h AM/PM)
        def _parse_time(ts):
            if not ts:
                return None
            s = ts.strip()
            if not s:
                return None
            try:
                lower = s.lower()
                if 'am' in lower or 'pm' in lower:
                    if lower.endswith('am') or lower.endswith('pm'):
                        s = s[:-2].strip() + ' ' + s[-2:].upper()
                    try:
                        return datetime.strptime(s, '%I:%M:%S %p').time()
                    except Exception:
                        return datetime.strptime(s, '%I:%M %p').time()
                try:
                    return datetime.strptime(s, '%H:%M:%S').time()
                except Exception:
                    return datetime.strptime(s, '%H:%M').time()
            except Exception:
                return None

        start_time = _parse_time(start_time_str)
        end_time = _parse_time(end_time_str)

        if start_time and end_time and start_time >= end_time:
            return JsonResponse({'success': False, 'error': 'Start time must be before end time'}, status=400)
        
        subject = None
        if subject_id:
            try:
                subject = Subject.objects.filter(id=subject_id).first()
            except Exception:
                subject = None
        
        section = None
        if section_id:
            try:
                section = Section.objects.filter(id=section_id).first()
            except Exception:
                section = None
        
        # Track what changed for attendance updates
        event_type_changed = ev.event_type != event_type
        date_changed = ev.date != date_obj
        section_changed = ev.section != section
        subject_changed = ev.subject != subject
        
        # Update the event
        ev.title = ' '.join(title.split())  # Normalize whitespace
        ev.date = date_obj
        ev.event_type = event_type
        ev.description = description
        ev.subject = subject
        ev.section = section
        ev.start_time = start_time
        ev.end_time = end_time
        ev.save()
        
        # If this is a holiday event and critical fields changed, update related attendances
        if ev.event_type == 'holiday' and (event_type_changed or date_changed or section_changed or subject_changed):
            try:
                # Remove old attendances linked to this event
                Attendance.objects.filter(calendar_event=ev).delete()
                
                # Create new attendances if still a holiday
                subjects_to_apply = [subject] if subject else Subject.objects.filter(is_active=True)
                settings = get_cached_settings()
                
                for subj in subjects_to_apply:
                    schedule = SubjectSchedule.objects.filter(subject=subj).filter(
                        Q(date=date_obj) | Q(day_of_week=date_obj.weekday())
                    ).first()
                    
                    class_start = None
                    class_end = None
                    if schedule:
                        class_start = getattr(schedule, 'time_start', None)
                        class_end = getattr(schedule, 'time_end', None)
                    if not class_start:
                        class_start = subj.schedule_time_start
                    if not class_end:
                        class_end = subj.schedule_time_end
                    if not class_start:
                        class_start = getattr(settings, 'class_start_time', None)
                    if not class_end:
                        class_end = getattr(settings, 'class_end_time', None)
                    
                    student_ids = StudentSubject.objects.filter(subject=subj).values_list('student_id', flat=True)
                    students = Student.objects.filter(id__in=student_ids)
                    
                    if section:
                        students = students.filter(section=section)
                    
                    for stud in students:
                        try:
                            with transaction.atomic():
                                Attendance.objects.update_or_create(
                                    student=stud,
                                    subject=subj,
                                    date=date_obj,
                                    schedule=None,
                                    defaults={
                                        'status': 'PRESENT',
                                        'time_in': class_start,
                                        'time_out': class_end,
                                        'calendar_event': ev
                                    }
                                )
                        except Exception:
                            logger.exception('Failed to update attendance for student %s on %s', stud.id, date_obj)
            except Exception:
                logger.exception('Failed to update holiday attendances for CalendarEvent %s', event_id)
        elif event_type_changed and ev.event_type != 'holiday':
            # If changed from holiday to non-holiday, remove all linked attendances
            try:
                Attendance.objects.filter(calendar_event=ev).delete()
            except Exception:
                logger.exception('Failed to remove attendances when changing event type')
        
        return JsonResponse({'success': True, 'id': ev.id, 'message': f"Event '{ev.title}' updated successfully"})
    except Exception as e:
        logger.error(f"Failed to update CalendarEvent {event_id}: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def events_delete_api(request, event_id):
    try:
        ev = CalendarEvent.objects.filter(id=event_id).first()
        if not ev:
            return JsonResponse({'success': False, 'error': 'Event not found'}, status=404)
        # Remove any attendance records that were created/applied because of this calendar event
        try:
            Attendance.objects.filter(calendar_event=ev).delete()
        except Exception:
            logger.exception('Failed to remove attendances linked to CalendarEvent %s', event_id)
        ev.delete()
        return JsonResponse({'success': True})
    except Exception as e:
        logger.error(f"Failed to delete CalendarEvent {event_id}: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def cleanup_holiday_absences(request):
    """
    Utility endpoint to clean up incorrect ABSENT records on dates with holiday events.
    This fixes any ABSENT records that were created before a holiday event was added.
    """
    try:
        # Get all holiday events
        holiday_events = CalendarEvent.objects.filter(event_type='holiday')
        
        total_fixed = 0
        for event in holiday_events:
            # Get subjects to apply (all if event is global, or specific subject)
            if event.subject:
                subjects_to_apply = [event.subject]
            else:
                subjects_to_apply = Subject.objects.filter(is_active=True)
            
            settings = get_cached_settings()
            
            for subj in subjects_to_apply:
                # Get schedule times
                schedule = SubjectSchedule.objects.filter(subject=subj).filter(
                    Q(date=event.date) | Q(day_of_week=event.date.weekday())
                ).first()

                class_start = None
                class_end = None
                if schedule:
                    class_start = getattr(schedule, 'time_start', None)
                    class_end = getattr(schedule, 'time_end', None)
                if not class_start:
                    class_start = subj.schedule_time_start
                if not class_end:
                    class_end = subj.schedule_time_end
                if not class_start:
                    class_start = getattr(settings, 'class_start_time', None)
                if not class_end:
                    class_end = getattr(settings, 'class_end_time', None)

                # Find all ABSENT records on this date for this subject
                absent_records = Attendance.objects.filter(
                    date=event.date,
                    subject=subj,
                    status='ABSENT'
                )
                
                # If event is for a specific section, only fix that section's students
                if event.section:
                    absent_records = absent_records.filter(student__section=event.section)
                
                # Update all to PRESENT
                for attendance in absent_records:
                    attendance.status = 'PRESENT'
                    attendance.time_in = class_start
                    attendance.time_out = class_end
                    attendance.calendar_event = event
                    attendance.save(update_fields=['status', 'time_in', 'time_out', 'calendar_event'])
                    total_fixed += 1
        
        return JsonResponse({
            'success': True,
            'message': f'Fixed {total_fixed} incorrect absence record(s) on holiday dates.',
            'total_fixed': total_fixed
        })
    except Exception as e:
        logger.error(f"Failed to cleanup holiday absences: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
def api_student_subjects(request, student_id):
    """Return JSON list of subjects the student is enrolled in, with a flag if the subject has a schedule today."""
    try:
        student = get_object_or_404(Student, id=student_id)

        # Security: ensure requester can view this student's info
        accessible_courses = get_user_accessible_courses(request.user)
        if not (request.user.is_superuser or request.user.is_staff) and not hasattr(request.user, 'adviser_profile'):
            if student.course not in accessible_courses:
                return JsonResponse({'success': False, 'error': "Permission denied."}, status=403)

        today = get_manila_now().date()
        day_of_week = today.weekday()

        subjects = StudentSubject.objects.filter(student=student).select_related('subject')
        data = []
        semesters = set()
        for ss in subjects:
            subject = ss.subject
            # Check if subject has a schedule for today (specific date or weekly)
            has_schedule = SubjectSchedule.objects.filter(
                subject=subject,
            ).filter(
                Q(date=today) | Q(date__isnull=True, day_of_week=day_of_week)
            ).exists()

            data.append({
                'id': subject.id,
                'code': subject.code,
                'name': subject.name,
                'display': f"{subject.code} - {subject.name}",
                'has_schedule_today': has_schedule,
                'semester': ss.semester,
                'academic_year': ss.academic_year,
            })
            semesters.add(ss.semester)

        return JsonResponse({'success': True, 'subjects': data, 'semesters': sorted(list(semesters))})
    except Exception as e:
        logger.error(f"Error in api_student_subjects: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
def api_sections(request):
    """API endpoint to get sections for dropdowns"""
    try:
        sections = Section.objects.filter(is_active=True).order_by('code')
        
        sections_data = [{
            'id': section.id,
            'code': section.code,
            'name': section.name,
            'display': f"{section.name} ({section.code})"
        } for section in sections]
        
        username = getattr(request.user, 'username', 'unknown')
        logger.info(f"api_sections: Returning {len(sections_data)} sections for user {username}")
        return JsonResponse({'success': True, 'sections': sections_data})
    except Exception as e:
        username = getattr(request.user, 'username', 'unknown')
        logger.error(f"Error in api_sections for user {username}: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
def api_advisers(request):
    """API endpoint to get advisers for dropdowns"""
    try:
        # For adding students, show all advisers to all logged-in users
        # The permission check happens when actually saving the student
        advisers = Adviser.objects.all().order_by('name')
        
        advisers_data = []
        for adviser in advisers:
            advisers_data.append({
                'id': adviser.id,
                'name': adviser.name,
                'email': adviser.email,
                'display': f"{adviser.name} ({adviser.email})"
            })
        
        username = getattr(request.user, 'username', 'unknown')
        logger.info(f"api_advisers: Returning {len(advisers_data)} advisers for user {username}")
        return JsonResponse({'success': True, 'advisers': advisers_data})
    except Exception as e:
        username = getattr(request.user, 'username', 'unknown')
        logger.error(f"Error in api_advisers for user {username}: {str(e)}", exc_info=True)
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@login_required
def api_instructors(request):
    """API endpoint to get instructors for dropdowns"""
    try:
        instructors = filter_instructors_by_user(request.user)
        instructors = instructors.filter(is_active=True).order_by('name')
        
        instructors_data = [{
            'id': instructor.id,
            'name': instructor.name,
            'email': instructor.email if hasattr(instructor, 'email') else '',
            'display': instructor.name
        } for instructor in instructors]
        
        return JsonResponse({'success': True, 'instructors': instructors_data})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


@login_required
def question_answer_statistics(request):
    """View to display question answering statistics by subject and overall, including top 10 highest quiz/exam scores"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        messages.error(request, "Student profile not found. Please contact administrator.")
        logout(request)
        return redirect('student_login')
    
    # Get filter parameters
    subject_id = request.GET.get('subject_id', '')
    folder_id = request.GET.get('folder_id', '')
    
    # Get all game sessions for this student
    game_sessions = GameSession.objects.filter(student=student).select_related('subject', 'question')
    
    # Overall statistics
    total_questions = game_sessions.count()
    correct_answers = game_sessions.filter(is_correct=True).count()
    overall_rate = round((correct_answers / total_questions * 100) if total_questions > 0 else 0, 2)
    
    # Subject-wise statistics
    subject_stats = []
    subjects = Subject.objects.filter(
        is_active=True,
        game_answers__student=student
    ).distinct().order_by('code')
    
    for subject in subjects:
        subject_sessions = game_sessions.filter(subject=subject)
        subject_total = subject_sessions.count()
        subject_correct = subject_sessions.filter(is_correct=True).count()
        subject_rate = round((subject_correct / subject_total * 100) if subject_total > 0 else 0, 2)
        
        # Calculate average response time
        avg_time = subject_sessions.aggregate(
            avg_response=Avg('time_taken_seconds')
        )['avg_response'] or 0
        avg_time_rounded = round(avg_time, 2)
        
        # Calculate fastest response time
        fastest_time = subject_sessions.aggregate(
            fastest=Min('time_taken_seconds')
        )['fastest'] or 0
        fastest_time_rounded = round(fastest_time, 2)
        
        subject_stats.append({
            'subject': subject,
            'total_questions': subject_total,
            'correct_answers': subject_correct,
            'wrong_answers': subject_total - subject_correct,
            'answer_rate': subject_rate,
            'avg_response_time': avg_time_rounded,
            'fastest_response_time': fastest_time_rounded,
        })
    
    # Sort by answer rate (highest first)
    subject_stats.sort(key=lambda x: x['answer_rate'], reverse=True)
    
    # Filter by subject if selected
    filtered_stats = subject_stats
    selected_subject = None
    if subject_id:
        try:
            selected_subject = Subject.objects.get(id=int(subject_id), is_active=True)
            filtered_stats = [s for s in subject_stats if s['subject'].id == int(subject_id)]
        except (ValueError, TypeError, Subject.DoesNotExist):
            pass
    
    # Get fastest students leaderboard (all students with fastest response times)
    # Only include students with high accuracy (70% or higher)
    fastest_students = []
    all_students = Student.objects.filter(year=student.year).exclude(id=student.id)
    
    MIN_SUCCESS_RATE = 70.0  # Minimum success rate to qualify for leaderboard
    MIN_QUESTIONS = 10  # Minimum questions answered to qualify
    
    for st in all_students:
        st_sessions = GameSession.objects.filter(student=st)
        if st_sessions.exists():
            avg_time = st_sessions.aggregate(avg_time=Avg('time_taken_seconds'))['avg_time'] or 0
            fastest_time = st_sessions.aggregate(fastest=Min('time_taken_seconds'))['fastest'] or 0
            total = st_sessions.count()
            correct = st_sessions.filter(is_correct=True).count()
            success_rate = round((correct / total * 100) if total > 0 else 0, 2)
            
            # Count unique questions answered (not total attempts)
            unique_questions = st_sessions.values('question').distinct().count()
            
            # Only add students with high success rate and minimum questions answered
            if success_rate >= MIN_SUCCESS_RATE and total >= MIN_QUESTIONS:
                fastest_students.append({
                    'student': st,
                    'avg_response_time': round(avg_time, 2),
                    'fastest_response_time': round(fastest_time, 2),
                    'total_questions': unique_questions,  # Show unique questions, not total attempts
                    'success_rate': success_rate,
                })
    
    # Include current student in the leaderboard if they qualify
    if game_sessions.exists():
        current_avg = game_sessions.aggregate(avg_time=Avg('time_taken_seconds'))['avg_time'] or 0
        current_fastest = game_sessions.aggregate(fastest=Min('time_taken_seconds'))['fastest'] or 0
        
        # Count unique questions answered for current student
        unique_questions_current = game_sessions.values('question').distinct().count()
        
        if overall_rate >= MIN_SUCCESS_RATE and total_questions >= MIN_QUESTIONS:
            fastest_students.append({
                'student': student,
                'avg_response_time': round(current_avg, 2),
                'fastest_response_time': round(current_fastest, 2),
                'total_questions': unique_questions_current,  # Show unique questions, not total attempts
                'success_rate': overall_rate,
                'is_current_user': True,
            })
    
    # Sort by combination: first by success rate (high), then by fastest response time (low)
    # This prioritizes accurate students, then ranks them by speed
    fastest_students.sort(key=lambda x: (-x['success_rate'], x['fastest_response_time'] if x['fastest_response_time'] > 0 else float('inf')))
    
    # Get Top 10 Highest Scores in Quizzes/Exams
    top_scores_qs = QuizAttempt.objects.select_related('student', 'subject', 'folder')
    
    # Filter by subject if selected
    if subject_id:
        try:
            top_scores_qs = top_scores_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    # Filter by folder if selected
    if folder_id:
        try:
            top_scores_qs = top_scores_qs.filter(folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    # Get top scores - group by student to avoid duplicates
    # Collect all unique student attempts
    seen_students = set()
    all_student_attempts = []
    
    for attempt in top_scores_qs:
        # Skip if we already have this student's score
        if attempt.student.id in seen_students:
            continue
            
        # Calculate percentage if we have total questions
        percentage = round((attempt.highest_score / attempt.total_questions_answered * 100) if attempt.total_questions_answered > 0 else 0, 2)
        
        all_student_attempts.append({
            'student': attempt.student,
            'subject': attempt.subject,
            'folder': attempt.folder,
            'highest_score': attempt.highest_score,
            'total_questions': attempt.total_questions_answered,
            'correct_answers': attempt.correct_answers,
            'percentage': percentage,
            'attempt_count': attempt.attempt_count,
            'last_attempt': attempt.last_attempt_at,
            'is_current_user': attempt.student.id == student.id,
        })
        
        # Mark this student as added
        seen_students.add(attempt.student.id)
    
    # Sort by: 1) Fewer attempts (1 is best), 2) Higher percentage, 3) Higher correct answers
    # This prioritizes students who got perfect scores on first attempt
    all_student_attempts.sort(key=lambda x: (x['attempt_count'], -x['percentage'], -x['correct_answers']))
    
    # Take top 10 and add ranks
    top_scores_list = []
    for idx, entry in enumerate(all_student_attempts[:10], start=1):
        entry['rank'] = idx
        top_scores_list.append(entry)
    
    # Get all folders for filter dropdown
    folders = QuestionFolder.objects.filter(is_active=True).select_related('subject')
    if subject_id:
        try:
            folders = folders.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    selected_folder = None
    if folder_id:
        try:
            selected_folder = QuestionFolder.objects.get(id=int(folder_id))
        except (ValueError, TypeError, QuestionFolder.DoesNotExist):
            pass
    
    # Get violations data for this student
    violations_qs = QuizViolation.objects.filter(student=student).select_related('subject', 'folder')
    
    # Filter violations by subject if selected
    if subject_id:
        try:
            violations_qs = violations_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    # Filter violations by folder if selected
    if folder_id:
        try:
            violations_qs = violations_qs.filter(folder_id=int(folder_id))
        except (ValueError, TypeError):
            pass
    
    # Get violations summary
    total_violations = violations_qs.count()
    violations_by_type = {}
    for violation in violations_qs:
        vtype = violation.get_violation_type_display()
        if vtype not in violations_by_type:
            violations_by_type[vtype] = {
                'count': 0,
                'total_occurrences': 0,
                'violations': []
            }
        violations_by_type[vtype]['count'] += 1
        violations_by_type[vtype]['total_occurrences'] += violation.violation_count
        violations_by_type[vtype]['violations'].append(violation)
    
    # Get recent violations (last 20)
    recent_violations = violations_qs[:20]
    
    context = {
        'student': student,
        'overall_rate': overall_rate,
        'total_questions': total_questions,
        'correct_answers': correct_answers,
        'wrong_answers': total_questions - correct_answers,
        'subject_stats': filtered_stats,
        'all_subjects': subjects,
        'selected_subject': selected_subject,
        'fastest_students': fastest_students[:20],  # Top 20 fastest students
        'top_10_scores': top_scores_list,
        'all_folders': folders,
        'selected_folder': selected_folder,
        'total_violations': total_violations,
        'violations_by_type': violations_by_type,
        'recent_violations': recent_violations,
    }
    
    return render(request, 'attendance/question_answer_statistics.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def question_list(request):
    """Display list of questions with filtering options"""
    from django.db.models import Q
    from django.core.paginator import Paginator
    
    # Base queryset
    questions_qs = Question.objects.select_related('subject', 'created_by').all()
    
    # Filter by user permissions
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            # Advisers see only their subjects' questions
            questions_qs = questions_qs.filter(
                Q(subject__instructor__adviser=request.user.adviser_profile) |
                Q(subject__adviser=request.user.adviser_profile)
            )
        elif not request.user.is_staff:
            # Non-staff without adviser profile can't see questions
            questions_qs = questions_qs.none()
    
    # Apply filters from GET parameters
    subject_id = request.GET.get('subject')
    folder_id = request.GET.get('folder')
    question_type = request.GET.get('type')
    difficulty = request.GET.get('difficulty')
    status = request.GET.get('status')
    search = request.GET.get('search')
    
    # Filter by subject - ensure only questions for selected subject are shown
    if subject_id:
        try:
            subject_id_int = int(subject_id)
            questions_qs = questions_qs.filter(subject_id=subject_id_int)
        except (ValueError, TypeError):
            questions_qs = questions_qs.none()
    
    # Filter by folder
    if folder_id:
        if folder_id == 'none':
            questions_qs = questions_qs.filter(folder__isnull=True)
        else:
            try:
                questions_qs = questions_qs.filter(folder_id=int(folder_id))
            except (ValueError, TypeError):
                pass
    
    if question_type:
        questions_qs = questions_qs.filter(question_type=question_type)
    
    if difficulty:
        questions_qs = questions_qs.filter(difficulty=difficulty)
    
    if status == 'active':
        questions_qs = questions_qs.filter(is_active=True)
    elif status == 'inactive':
        questions_qs = questions_qs.filter(is_active=False)
    
    if search:
        questions_qs = questions_qs.filter(
            Q(question_text__icontains=search) |
            Q(option_a__icontains=search) |
            Q(option_b__icontains=search) |
            Q(option_c__icontains=search) |
            Q(option_d__icontains=search) |
            Q(subject__code__icontains=search) |
            Q(subject__name__icontains=search)
        )
    
    # Order by newest first
    questions_qs = questions_qs.order_by('-created_at')
    
    # Annotate questions with quiz statistics
    from django.db.models import Count, Avg
    questions_qs = questions_qs.annotate(
        total_attempts=Count('game_answers'),
        correct_attempts=Count('game_answers', filter=Q(game_answers__is_correct=True)),
        unique_students=Count('game_answers__student', distinct=True),
        avg_time=Avg('game_answers__time_taken_seconds')
    )
    
    # Pagination
    paginator = Paginator(questions_qs, 20)
    page_number = request.GET.get('page', 1)
    questions = paginator.get_page(page_number)
    
    # Add calculated fields for each question
    for question in questions:
        if question.total_attempts > 0:
            question.wrong_attempts = question.total_attempts - question.correct_attempts
            question.accuracy_percentage = round((question.correct_attempts / question.total_attempts) * 100)
        else:
            question.wrong_attempts = 0
            question.accuracy_percentage = 0
    
    # Get subjects for filter dropdown with question counts
    from django.db.models import Count
    
    if request.user.is_superuser or request.user.is_staff:
        subjects = Subject.objects.annotate(
            question_count=Count('questions', filter=Q(questions__is_active=True))
        ).order_by('code')
    elif hasattr(request.user, 'adviser_profile'):
        subjects = Subject.objects.filter(
            Q(instructor__adviser=request.user.adviser_profile) |
            Q(adviser=request.user.adviser_profile)
        ).annotate(
            question_count=Count('questions', filter=Q(questions__is_active=True))
        ).distinct().order_by('code')
    else:
        subjects = Subject.objects.none()
    
    # Statistics
    total_questions = Question.objects.count()
    active_questions = Question.objects.filter(is_active=True).count()
    subjects_with_questions = Question.objects.values('subject').distinct().count()
    
    # Quiz statistics
    total_quiz_attempts = GameSession.objects.count()
    total_students_participated = GameSession.objects.values('student').distinct().count()
    
    # Get selected subject for context
    selected_subject = None
    if subject_id:
        try:
            selected_subject = Subject.objects.get(id=int(subject_id))
        except (Subject.DoesNotExist, ValueError, TypeError):
            pass
    
    # Get folders for the selected subject (for filter dropdown)
    folders = QuestionFolder.objects.none()
    if selected_subject:
        folders = QuestionFolder.objects.filter(
            subject=selected_subject,
            is_active=True
        ).annotate(
            question_count=Count('questions', filter=Q(questions__is_active=True), distinct=True)
        ).order_by('name')
    
    # Get selected folder for context
    selected_folder = None
    if folder_id and folder_id != 'none':
        try:
            selected_folder = QuestionFolder.objects.get(id=int(folder_id))
        except (QuestionFolder.DoesNotExist, ValueError, TypeError):
            pass
    
    context = {
        'questions': questions,
        'subjects': subjects,
        'folders': folders,
        'selected_subject': selected_subject,
        'selected_folder': selected_folder,
        'question_types': Question.QUESTION_TYPE_CHOICES,
        'difficulty_levels': Question.DIFFICULTY_CHOICES,
        'total_questions': total_questions,
        'active_questions': active_questions,
        'subjects_with_questions': subjects_with_questions,
        'total_quiz_attempts': total_quiz_attempts,
        'total_students_participated': total_students_participated,
        'current_filters': {
            'subject': subject_id,
            'folder': folder_id,
            'type': question_type,
            'difficulty': difficulty,
            'status': status,
            'search': search,
        }
    }
    
    return render(request, 'attendance/question_list.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def question_setup(request):
    """Step 1: Select subject and folder for question creation OR schedule an exam/quiz"""
    from .forms import QuestionSetupForm, ExamScheduleForm
    from .models import ExamSchedule
    from .email_utils import send_exam_notification_emails
    from django.urls import reverse
    
    # Determine which form to show
    show_exam_schedule = request.GET.get('schedule_exam', False) or request.POST.get('schedule_exam', False)
    
    if show_exam_schedule:
        # Handle exam scheduling
        if request.method == 'POST':
            form = ExamScheduleForm(request.POST, user=request.user)
            if form.is_valid():
                exam_schedule = form.save(commit=False)
                exam_schedule.created_by = request.user
                exam_schedule.save()
                
                messages.success(request, f'Exam/Quiz "{exam_schedule.title}" scheduled successfully for {exam_schedule.available_date} at {exam_schedule.available_time}!')
                
                # Send notification emails immediately
                try:
                    success_count, failed_count, results = send_exam_notification_emails(exam_schedule, silent=False)
                    
                    if success_count > 0:
                        messages.success(request, f'Notifications sent to {success_count} student(s).')
                    
                    if failed_count > 0:
                        messages.warning(request, f'Failed to send {failed_count} notification(s).')
                        
                except Exception as e:
                    messages.error(request, f'Error sending notifications: {str(e)}')
                
                return redirect('question_setup')
        else:
            form = ExamScheduleForm(user=request.user)
        
        # Get existing schedules for display
        if request.user.is_superuser:
            schedules = ExamSchedule.objects.all().select_related('subject', 'folder').order_by('-available_date', '-available_time')[:10]
        elif hasattr(request.user, 'adviser_profile'):
            from django.db.models import Q
            schedules = ExamSchedule.objects.filter(
                Q(subject__instructor__adviser=request.user.adviser_profile) | 
                Q(subject__adviser=request.user.adviser_profile)
            ).select_related('subject', 'folder').order_by('-available_date', '-available_time')[:10]
        else:
            schedules = ExamSchedule.objects.none()
        
        context = {
            'form': form,
            'show_exam_schedule': True,
            'schedules': schedules,
        }
        return render(request, 'attendance/question_setup.html', context)
    
    else:
        # Handle normal question setup
        if request.method == 'POST':
            form = QuestionSetupForm(request.POST, user=request.user)
            if form.is_valid():
                # Store subject and folder in session
                subject = form.cleaned_data['subject']
                folder = form.cleaned_data.get('folder')
                
                # Validate that a folder is selected
                if not folder:
                    messages.error(request, 'Please select a folder before proceeding. All questions must be organized in folders.')
                    context = {
                        'form': form,
                        'show_exam_schedule': False,
                    }
                    return render(request, 'attendance/question_setup.html', context)
                
                request.session['question_subject_id'] = subject.id
                request.session['question_folder_id'] = folder.id
                request.session.modified = True
                
                # Redirect to the actual question creation page
                return redirect('question_create')
        else:
            form = QuestionSetupForm(user=request.user)
        
        context = {
            'form': form,
            'show_exam_schedule': False,
        }
        return render(request, 'attendance/question_setup.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def question_create(request):
    """Create new question(s) - Step 2: After selecting subject and folder"""
    from .forms import QuestionForm
    from django.urls import reverse
    from django.http import JsonResponse
    
    # Get subject and folder from session
    subject_id = request.session.get('question_subject_id')
    folder_id = request.session.get('question_folder_id')
    
    if not subject_id:
        if request.headers.get('Content-Type') == 'application/json':
            return JsonResponse({'success': False, 'error': 'Please select a subject first.'})
        messages.warning(request, 'Please select a subject first.')
        return redirect('question_setup')
    
    try:
        subject = Subject.objects.get(id=subject_id)
        folder = QuestionFolder.objects.get(id=folder_id) if folder_id else None
    except (Subject.DoesNotExist, QuestionFolder.DoesNotExist):
        if request.headers.get('Content-Type') == 'application/json':
            return JsonResponse({'success': False, 'error': 'Invalid subject or folder.'})
        messages.error(request, 'Invalid subject or folder.')
        # Clear session
        request.session.pop('question_subject_id', None)
        request.session.pop('question_folder_id', None)
        return redirect('question_setup')
    
    if request.method == 'POST':
        # Check if this is a FormData request with files (from enhanced UI with images)
        if request.POST.get('questions_json'):
            try:
                questions_list = json.loads(request.POST.get('questions_json'))
                
                if not questions_list:
                    return JsonResponse({'success': False, 'error': 'No questions provided.'})
                
                created_count = 0
                errors = []
                
                for idx, q_data in enumerate(questions_list, 1):
                    try:
                        question_text = q_data.get('question_text')
                        
                        # Check for duplicate question
                        if Question.objects.filter(
                            subject=subject,
                            folder=folder,
                            question_text=question_text
                        ).exists():
                            errors.append(f"Question #{idx}: Duplicate question already exists in this folder")
                            continue
                        
                        # Prepare common fields
                        question_data = {
                            'question_text': question_text,
                            'question_type': q_data.get('question_type', 'multiple_choice'),
                            'difficulty': q_data.get('difficulty', 'medium'),
                            'explanation': q_data.get('explanation', ''),
                            'points': q_data.get('points', 1),
                            'is_active': q_data.get('is_active', True),
                            'subject': subject,
                            'folder': folder,
                            'created_by': request.user
                        }
                        
                        # Add type-specific fields
                        q_type = q_data.get('question_type', 'multiple_choice')
                        
                        if q_type in ['multiple_choice', 'dropdown', 'true_false', 'checkboxes']:
                            # Add options for choice-based questions
                            question_data.update({
                                'option_a': q_data.get('option_a', ''),
                                'option_b': q_data.get('option_b', ''),
                                'option_c': q_data.get('option_c', ''),
                                'option_d': q_data.get('option_d', ''),
                            })
                            
                            if q_type == 'checkboxes':
                                # For checkboxes, store multiple answers
                                question_data['checkbox_answers'] = q_data.get('checkbox_answers', '')
                            else:
                                # For single answer questions
                                question_data['correct_answer'] = q_data.get('correct_answer', '')
                        
                        elif q_type in ['short_answer', 'paragraph']:
                            # For text-based answers
                            question_data.update({
                                'answer_text': q_data.get('answer_text', ''),
                                'case_sensitive': q_data.get('case_sensitive', False),
                            })
                        else:
                            # For other types (calculation, concept, application)
                            question_data.update({
                                'option_a': q_data.get('option_a', ''),
                                'option_b': q_data.get('option_b', ''),
                                'option_c': q_data.get('option_c', ''),
                                'option_d': q_data.get('option_d', ''),
                                'correct_answer': q_data.get('correct_answer', ''),
                            })
                        
                        question = Question.objects.create(**question_data)
                        
                        # Handle image upload if present
                        image_key = f'image_{idx-1}'  # Frontend will send as image_0, image_1, etc.
                        if image_key in request.FILES:
                            question.image = request.FILES[image_key]
                            question.save()
                        
                        created_count += 1
                    except Exception as e:
                        errors.append(f"Question #{idx}: {str(e)}")
                
                if created_count > 0:
                    return JsonResponse({
                        'success': True,
                        'message': f'Successfully created {created_count} question(s)!',
                        'created_count': created_count,
                        'errors': errors
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'error': 'Failed to create questions.',
                        'errors': errors
                    })
                    
            except json.JSONDecodeError:
                return JsonResponse({'success': False, 'error': 'Invalid JSON data.'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        
        # Check if this is a JSON request (from enhanced UI without images - backward compatible)
        elif request.headers.get('Content-Type') == 'application/json':
            try:
                data = json.loads(request.body)
                questions_list = data.get('questions', [])
                
                if not questions_list:
                    return JsonResponse({'success': False, 'error': 'No questions provided.'})
                
                created_count = 0
                errors = []
                
                for idx, q_data in enumerate(questions_list, 1):
                    try:
                        question_text = q_data.get('question_text')
                        
                        # Check for duplicate question
                        if Question.objects.filter(
                            subject=subject,
                            folder=folder,
                            question_text=question_text
                        ).exists():
                            errors.append(f"Question #{idx}: Duplicate question already exists in this folder")
                            continue
                        
                        # Prepare common fields
                        question_data = {
                            'question_text': question_text,
                            'question_type': q_data.get('question_type', 'multiple_choice'),
                            'difficulty': q_data.get('difficulty', 'medium'),
                            'explanation': q_data.get('explanation', ''),
                            'points': q_data.get('points', 1),
                            'is_active': q_data.get('is_active', True),
                            'subject': subject,
                            'folder': folder,
                            'created_by': request.user
                        }
                        
                        # Add type-specific fields
                        q_type = q_data.get('question_type', 'multiple_choice')
                        
                        if q_type in ['multiple_choice', 'dropdown', 'true_false', 'checkboxes']:
                            # Add options for choice-based questions
                            question_data.update({
                                'option_a': q_data.get('option_a', ''),
                                'option_b': q_data.get('option_b', ''),
                                'option_c': q_data.get('option_c', ''),
                                'option_d': q_data.get('option_d', ''),
                            })
                            
                            if q_type == 'checkboxes':
                                # For checkboxes, store multiple answers
                                question_data['checkbox_answers'] = q_data.get('checkbox_answers', '')
                            else:
                                # For single answer questions
                                question_data['correct_answer'] = q_data.get('correct_answer', '')
                        
                        elif q_type in ['short_answer', 'paragraph']:
                            # For text-based answers
                            question_data.update({
                                'answer_text': q_data.get('answer_text', ''),
                                'case_sensitive': q_data.get('case_sensitive', False),
                            })
                        else:
                            # For other types (calculation, concept, application)
                            question_data.update({
                                'option_a': q_data.get('option_a', ''),
                                'option_b': q_data.get('option_b', ''),
                                'option_c': q_data.get('option_c', ''),
                                'option_d': q_data.get('option_d', ''),
                                'correct_answer': q_data.get('correct_answer', ''),
                            })
                        
                        question = Question.objects.create(**question_data)
                        created_count += 1
                    except Exception as e:
                        errors.append(f"Question #{idx}: {str(e)}")
                
                if created_count > 0:
                    return JsonResponse({
                        'success': True,
                        'message': f'Successfully created {created_count} question(s)!',
                        'created_count': created_count,
                        'errors': errors
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'error': 'Failed to create questions.',
                        'errors': errors
                    })
                    
            except json.JSONDecodeError:
                return JsonResponse({'success': False, 'error': 'Invalid JSON data.'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        
        # Handle traditional form submission
        questions_data = request.POST.get('questions_data')
        
        if questions_data:
            # Handle multiple questions
            try:
                questions_list = json.loads(questions_data)
                created_count = 0
                errors = []
                
                for idx, q_data in enumerate(questions_list, 1):
                    # Create a form with this question's data
                    form = QuestionForm(q_data, user=request.user)
                    if form.is_valid():
                        question = form.save(commit=False)
                        question.created_by = request.user
                        question.subject = subject
                        question.folder = folder
                        question.save()
                        created_count += 1
                    else:
                        errors.append(f"Question #{idx}: {', '.join([f'{k}: {v[0]}' for k, v in form.errors.items()])}")
                
                if created_count > 0:
                    messages.success(request, f'Successfully created {created_count} question(s) for {subject.code}!')
                
                if errors:
                    for error in errors:
                        messages.error(request, error)
                
                # Option to continue adding more questions or go back to list
                if request.POST.get('add_more'):
                    return redirect('question_create')
                else:
                    # Clear session
                    request.session.pop('question_subject_id', None)
                    request.session.pop('question_folder_id', None)
                    return redirect(f"{reverse('question_list')}?subject={subject_id}")
                
            except json.JSONDecodeError:
                messages.error(request, 'Invalid question data format.')
        else:
            # Handle single question
            form = QuestionForm(request.POST, request.FILES, user=request.user)
            if form.is_valid():
                question = form.save(commit=False)
                question.created_by = request.user
                question.subject = subject
                question.folder = folder
                question.save()
                messages.success(request, f'Question created successfully for {subject.code}!')
                
                # Option to continue adding more questions or go back to list
                if request.POST.get('add_more'):
                    return redirect('question_create')
                else:
                    # Clear session
                    request.session.pop('question_subject_id', None)
                    request.session.pop('question_folder_id', None)
                    return redirect(f"{reverse('question_list')}?subject={subject_id}")
    else:
        # Check if user wants enhanced UI (default to enhanced)
        use_enhanced = request.GET.get('enhanced', 'true').lower() == 'true'
        
        # Get default points from system settings
        settings = get_cached_settings()
        default_points = settings.default_question_points if settings else 1
        
        if use_enhanced:
            context = {
                'subject': subject,
                'folder': folder,
                'default_points': default_points,
            }
            return render(request, 'attendance/question_create_enhanced.html', context)
        else:
            form = QuestionForm(user=request.user)
            context = {
                'form': form,
                'subject': subject,
                'folder': folder,
                'default_points': default_points,
            }
            return render(request, 'attendance/question_form.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def question_edit(request, pk):
    """Edit an existing question"""
    from .forms import QuestionForm
    from django.db.models import Q
    from django.http import JsonResponse
    
    question = get_object_or_404(Question, pk=pk)
    
    # Permission check: only creator, advisers of the subject, or superuser can edit
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not (question.subject.instructor and question.subject.instructor.adviser == request.user.adviser_profile) and \
               not (question.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to edit this question.")
                return redirect('question_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to edit questions.")
            return redirect('question_list')
    
    if request.method == 'POST':
        # Check if this is a FormData request with files (from enhanced UI)
        if request.POST.get('question_json'):
            try:
                data = json.loads(request.POST.get('question_json'))
                
                # Update question fields
                question.question_text = data.get('question_text', question.question_text)
                question.question_type = data.get('question_type', question.question_type)
                question.difficulty = data.get('difficulty', question.difficulty)
                question.explanation = data.get('explanation', '')
                question.is_active = data.get('is_active', True)
                
                # Update type-specific fields
                q_type = data.get('question_type', question.question_type)
                
                if q_type in ['short_answer', 'paragraph']:
                    # For text-based answers
                    question.answer_text = data.get('answer_text', '')
                    question.case_sensitive = data.get('case_sensitive', False)
                    # Clear option fields
                    question.option_a = ''
                    question.option_b = ''
                    question.option_c = ''
                    question.option_d = ''
                    question.correct_answer = ''
                    question.checkbox_answers = ''
                elif q_type == 'checkboxes':
                    # For checkboxes
                    question.option_a = data.get('option_a', '')
                    question.option_b = data.get('option_b', '')
                    question.option_c = data.get('option_c', '')
                    question.option_d = data.get('option_d', '')
                    question.checkbox_answers = data.get('checkbox_answers', '')
                    question.correct_answer = ''
                    question.answer_text = ''
                    question.case_sensitive = False
                else:
                    # For other option-based questions
                    question.option_a = data.get('option_a', '')
                    question.option_b = data.get('option_b', '')
                    question.option_c = data.get('option_c', '')
                    question.option_d = data.get('option_d', '')
                    question.correct_answer = data.get('correct_answer', '')
                    question.checkbox_answers = ''
                    question.answer_text = ''
                    question.case_sensitive = False
                
                # Handle image upload if present
                if 'image' in request.FILES:
                    question.image = request.FILES['image']
                elif data.get('remove_image'):
                    question.image = None
                
                question.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Question updated successfully!'
                })
                
            except json.JSONDecodeError:
                return JsonResponse({'success': False, 'error': 'Invalid JSON data.'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        
        # Check if this is a JSON request (from enhanced UI without files - backward compatible)
        elif request.headers.get('Content-Type') == 'application/json':
            try:
                data = json.loads(request.body)
                
                # Update question fields
                question.question_text = data.get('question_text', question.question_text)
                question.question_type = data.get('question_type', question.question_type)
                question.difficulty = data.get('difficulty', question.difficulty)
                question.explanation = data.get('explanation', '')
                question.is_active = data.get('is_active', True)
                
                # Update type-specific fields
                q_type = data.get('question_type', question.question_type)
                
                if q_type in ['short_answer', 'paragraph']:
                    # For text-based answers
                    question.answer_text = data.get('answer_text', '')
                    question.case_sensitive = data.get('case_sensitive', False)
                    # Clear option fields
                    question.option_a = ''
                    question.option_b = ''
                    question.option_c = ''
                    question.option_d = ''
                    question.correct_answer = ''
                    question.checkbox_answers = ''
                elif q_type == 'checkboxes':
                    # For checkboxes
                    question.option_a = data.get('option_a', '')
                    question.option_b = data.get('option_b', '')
                    question.option_c = data.get('option_c', '')
                    question.option_d = data.get('option_d', '')
                    question.checkbox_answers = data.get('checkbox_answers', '')
                    question.correct_answer = ''
                    question.answer_text = ''
                    question.case_sensitive = False
                else:
                    # For other option-based questions
                    question.option_a = data.get('option_a', '')
                    question.option_b = data.get('option_b', '')
                    question.option_c = data.get('option_c', '')
                    question.option_d = data.get('option_d', '')
                    question.correct_answer = data.get('correct_answer', '')
                    question.checkbox_answers = ''
                    question.answer_text = ''
                    question.case_sensitive = False
                
                question.save()
                
                return JsonResponse({
                    'success': True,
                    'message': 'Question updated successfully!'
                })
                
            except json.JSONDecodeError:
                return JsonResponse({'success': False, 'error': 'Invalid JSON data.'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
                
                return JsonResponse({
                    'success': True,
                    'message': 'Question updated successfully!'
                })
                
            except json.JSONDecodeError:
                return JsonResponse({'success': False, 'error': 'Invalid JSON data.'})
            except Exception as e:
                return JsonResponse({'success': False, 'error': str(e)})
        
        # Handle traditional form submission
        form = QuestionForm(request.POST, request.FILES, instance=question, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, f'Question updated successfully!')
            return redirect('question_list')
    else:
        # Check if user wants enhanced UI (default to enhanced)
        use_enhanced = request.GET.get('enhanced', 'true').lower() == 'true'
        
        if use_enhanced:
            context = {
                'question': question,
            }
            return render(request, 'attendance/question_edit_enhanced.html', context)
        else:
            form = QuestionForm(instance=question, user=request.user)
            return render(request, 'attendance/question_form.html', {'form': form})
    
    # Fallback for POST errors
    form = QuestionForm(instance=question, user=request.user)
    return render(request, 'attendance/question_form.html', {'form': form})


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
@require_http_methods(["POST"])
def question_delete(request, pk):
    """Delete a question"""
    question = get_object_or_404(Question, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not (question.subject.instructor and question.subject.instructor.adviser == request.user.adviser_profile) and \
               not (question.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to delete this question.")
                return redirect('question_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to delete questions.")
            return redirect('question_list')
    
    # Store subject and folder for potential redirect back to create page
    subject_id = question.subject.id
    folder_id = question.folder.id if question.folder else None
    
    question.delete()
    messages.success(request, 'Question deleted successfully!')
    
    # Check if we should redirect back to create page
    # (if the session still has the same subject/folder context)
    session_subject_id = request.session.get('question_subject_id')
    session_folder_id = request.session.get('question_folder_id')
    
    if session_subject_id == subject_id and session_folder_id == folder_id:
        # User is in the middle of creating questions, redirect back to create page
        return redirect('question_create')
    
    return redirect('question_list')


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
@require_http_methods(["POST"])
def delete_all_questions(request):
    """Delete all questions (with optional filters)"""
    from django.db.models import Q
    
    # Get filter parameters from POST
    subject_id = request.POST.get('subject')
    folder_id = request.POST.get('folder')
    question_type = request.POST.get('type')
    difficulty = request.POST.get('difficulty')
    status = request.POST.get('status')
    
    # Base queryset
    questions_qs = Question.objects.all()
    
    # Apply permission-based filtering
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            # Advisers can only delete questions from their subjects
            questions_qs = questions_qs.filter(
                Q(subject__instructor__adviser=request.user.adviser_profile) |
                Q(subject__adviser=request.user.adviser_profile)
            )
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to delete questions.")
            return redirect('question_list')
    
    # Apply filters if provided
    if subject_id:
        try:
            questions_qs = questions_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            pass
    
    if folder_id:
        if folder_id == 'none':
            questions_qs = questions_qs.filter(folder__isnull=True)
        else:
            try:
                questions_qs = questions_qs.filter(folder_id=int(folder_id))
            except (ValueError, TypeError):
                pass
    
    if question_type:
        questions_qs = questions_qs.filter(question_type=question_type)
    
    if difficulty:
        questions_qs = questions_qs.filter(difficulty=difficulty)
    
    if status == 'active':
        questions_qs = questions_qs.filter(is_active=True)
    elif status == 'inactive':
        questions_qs = questions_qs.filter(is_active=False)
    
    # Count questions to delete
    count = questions_qs.count()
    
    if count == 0:
        messages.warning(request, "No questions found matching the selected filters.")
    else:
        # Delete all matching questions
        questions_qs.delete()
        
        if count == 1:
            messages.success(request, "1 question deleted successfully!")
        else:
            messages.success(request, f"{count} questions deleted successfully!")
    
    # Redirect back to question list with filters preserved
    redirect_url = reverse('question_list')
    params = []
    if subject_id:
        params.append(f'subject={subject_id}')
    if folder_id:
        params.append(f'folder={folder_id}')
    if question_type:
        params.append(f'type={question_type}')
    if difficulty:
        params.append(f'difficulty={difficulty}')
    if status:
        params.append(f'status={status}')
    
    if params:
        redirect_url += '?' + '&'.join(params)
    
    return redirect(redirect_url)


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def question_scores(request, pk):
    """Display student scores for a specific question"""
    question = get_object_or_404(Question.objects.select_related('subject', 'created_by'), pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not (question.subject.instructor and question.subject.instructor.adviser == request.user.adviser_profile) and \
               not (question.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to view scores for this question.")
                return redirect('question_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to view question scores.")
            return redirect('question_list')
    
    # Get all game sessions for this question
    game_sessions = GameSession.objects.filter(
        question=question
    ).select_related('student', 'subject').order_by('-answered_at')
    
    # Calculate statistics
    total_attempts = game_sessions.count()
    correct_attempts = game_sessions.filter(is_correct=True).count()
    wrong_attempts = total_attempts - correct_attempts
    unique_students = game_sessions.values('student').distinct().count()
    
    # Calculate accuracy percentage
    accuracy = 0
    if total_attempts > 0:
        accuracy = round((correct_attempts / total_attempts) * 100, 1)
    
    # Average time taken
    avg_time = game_sessions.aggregate(avg_time=Avg('time_taken_seconds'))['avg_time'] or 0
    avg_time = round(avg_time, 1)
    
    # Get student performance summary
    from django.db.models import Count, Case, When, IntegerField
    student_performance = game_sessions.values(
        'student__id', 'student__name', 'student__rfid_id'
    ).annotate(
        total_attempts=Count('id'),
        correct_count=Count(Case(When(is_correct=True, then=1), output_field=IntegerField())),
        wrong_count=Count(Case(When(is_correct=False, then=1), output_field=IntegerField())),
        avg_time=Avg('time_taken_seconds'),
        last_attempt=Max('answered_at')
    ).order_by('-correct_count', 'avg_time')
    
    # Add accuracy percentage to each student
    for perf in student_performance:
        if perf['total_attempts'] > 0:
            perf['accuracy'] = round((perf['correct_count'] / perf['total_attempts']) * 100, 1)
        else:
            perf['accuracy'] = 0
        perf['avg_time'] = round(perf['avg_time'], 1) if perf['avg_time'] else 0
    
    context = {
        'question': question,
        'game_sessions': game_sessions[:50],  # Show last 50 attempts
        'total_attempts': total_attempts,
        'correct_attempts': correct_attempts,
        'wrong_attempts': wrong_attempts,
        'unique_students': unique_students,
        'accuracy': accuracy,
        'avg_time': avg_time,
        'student_performance': student_performance,
        'show_all': request.GET.get('show_all') == 'true',
    }
    
    return render(request, 'attendance/question_scores.html', context)


# Question Folder Management Views

@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_list(request):
    """Display list of question folders with ability to manage them"""
    from django.db.models import Count, Q
    
    # Get subject filter
    subject_id = request.GET.get('subject')
    
    # Base queryset with question counts and student count (only students with submitted quizzes and scores)
    folders_qs = QuestionFolder.objects.select_related('subject', 'created_by').annotate(
        question_count=Count('questions', filter=Q(questions__is_active=True), distinct=True),
        student_count=Count(
            'attempts__student',
            filter=Q(
                attempts__attempt_count__gt=0,
                attempts__total_questions_answered__gt=0
            ),
            distinct=True
        )
    )
    
    # Filter by user permissions
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            folders_qs = folders_qs.filter(
                Q(subject__instructor__adviser=request.user.adviser_profile) |
                Q(subject__adviser=request.user.adviser_profile)
            )
        elif not request.user.is_staff:
            folders_qs = folders_qs.none()
    
    # Filter by subject if specified
    if subject_id:
        try:
            folders_qs = folders_qs.filter(subject_id=int(subject_id))
        except (ValueError, TypeError):
            folders_qs = folders_qs.none()
    
    # Get subjects for filter
    if request.user.is_superuser or request.user.is_staff:
        subjects = Subject.objects.filter(is_active=True).order_by('code')
    elif hasattr(request.user, 'adviser_profile'):
        subjects = Subject.objects.filter(
            Q(instructor__adviser=request.user.adviser_profile) |
            Q(adviser=request.user.adviser_profile)
        ).distinct().order_by('code')
    else:
        subjects = Subject.objects.none()
    
    # Statistics
    total_folders = folders_qs.count()
    active_folders = folders_qs.filter(is_active=True).count()
    
    context = {
        'folders': folders_qs.order_by('subject__code', 'name'),
        'subjects': subjects,
        'total_folders': total_folders,
        'active_folders': active_folders,
        'selected_subject_id': subject_id,
    }
    
    return render(request, 'attendance/folder_list.html', context)


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_create(request):
    """Create a new question folder"""
    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        
        if not subject_id or not name:
            messages.error(request, 'Subject and folder name are required.')
            return redirect('folder_list')
        
        try:
            subject = Subject.objects.get(id=int(subject_id))
            
            # Permission check
            if not request.user.is_superuser:
                if hasattr(request.user, 'adviser_profile'):
                    if not ((subject.instructor and subject.instructor.adviser == request.user.adviser_profile) or 
                           subject.adviser == request.user.adviser_profile):
                        messages.error(request, "You don't have permission to create folders for this subject.")
                        return redirect('folder_list')
                elif not request.user.is_staff:
                    messages.error(request, "You don't have permission to create folders.")
                    return redirect('folder_list')
            
            # Check if folder with same name already exists for this subject
            if QuestionFolder.objects.filter(subject=subject, name=name).exists():
                messages.error(request, f'A folder named "{name}" already exists for {subject.code}.')
                return redirect('folder_list')
            
            # Get max_attempts value
            max_attempts = request.POST.get('max_attempts', '0')
            try:
                max_attempts = int(max_attempts) if max_attempts else 0
                if max_attempts < 0:
                    max_attempts = 0
            except ValueError:
                max_attempts = 0
            
            # Get time_limit_minutes value
            time_limit_minutes = request.POST.get('time_limit_minutes', '30')
            try:
                time_limit_minutes = int(time_limit_minutes) if time_limit_minutes else 30
                if time_limit_minutes < 0:
                    time_limit_minutes = 0
            except ValueError:
                time_limit_minutes = 30
            
            # Create folder
            folder = QuestionFolder.objects.create(
                subject=subject,
                name=name,
                description=description,
                created_by=request.user,
                timer_enabled=request.POST.get('timer_enabled') == 'on',
                time_limit_minutes=time_limit_minutes,
                show_answer_feedback=False,
                enable_next_button=False,
                max_attempts=max_attempts
            )
            
            messages.success(request, f'Folder "{name}" created successfully for {subject.code}!')
            return redirect('folder_list')
            
        except Subject.DoesNotExist:
            messages.error(request, 'Invalid subject selected.')
            return redirect('folder_list')
        except Exception as e:
            messages.error(request, f'Error creating folder: {str(e)}')
            return redirect('folder_list')
    
    return redirect('folder_list')


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_edit(request, pk):
    """Edit a question folder"""
    folder = get_object_or_404(QuestionFolder, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not ((folder.subject.instructor and folder.subject.instructor.adviser == request.user.adviser_profile) or 
                   folder.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to edit this folder.")
                return redirect('folder_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to edit folders.")
            return redirect('folder_list')
    
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        is_active = request.POST.get('is_active') == 'on'
        timer_enabled = request.POST.get('timer_enabled') == 'on'
        
        # Get max_attempts value
        max_attempts = request.POST.get('max_attempts', '0')
        try:
            max_attempts = int(max_attempts) if max_attempts else 0
            if max_attempts < 0:
                max_attempts = 0
        except ValueError:
            max_attempts = 0
        
        # Get time_limit_minutes value
        time_limit_minutes = request.POST.get('time_limit_minutes', '30')
        try:
            time_limit_minutes = int(time_limit_minutes) if time_limit_minutes else 30
            if time_limit_minutes < 0:
                time_limit_minutes = 0
        except ValueError:
            time_limit_minutes = 30
        
        if not name:
            messages.error(request, 'Folder name is required.')
            return redirect('folder_list')
        
        # Check if folder with same name already exists for this subject (excluding current folder)
        if QuestionFolder.objects.filter(subject=folder.subject, name=name).exclude(pk=folder.pk).exists():
            messages.error(request, f'A folder named "{name}" already exists for {folder.subject.code}.')
            return redirect('folder_list')
        
        folder.name = name
        folder.description = description
        folder.is_active = is_active
        folder.timer_enabled = timer_enabled
        folder.time_limit_minutes = time_limit_minutes
        folder.show_answer_feedback = False
        folder.enable_next_button = False
        folder.max_attempts = max_attempts
        folder.save()
        
        messages.success(request, f'Folder "{name}" updated successfully!')
        return redirect('folder_list')
    
    return redirect('folder_list')


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_delete(request, pk):
    """Delete a question folder"""
    folder = get_object_or_404(QuestionFolder, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not ((folder.subject.instructor and folder.subject.instructor.adviser == request.user.adviser_profile) or 
                   folder.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to delete this folder.")
                return redirect('folder_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to delete folders.")
            return redirect('folder_list')
    
    if request.method == 'POST':
        # Check if folder has questions
        question_count = folder.questions.count()
        if question_count > 0:
            # Set folder to None for all questions in this folder
            folder.questions.update(folder=None)
            messages.warning(request, f'Folder "{folder.name}" deleted. {question_count} question(s) were moved to "No Folder".')
        else:
            messages.success(request, f'Folder "{folder.name}" deleted successfully!')
        
        folder.delete()
        return redirect('folder_list')
    
    return redirect('folder_list')


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_duplicate(request, pk):
    """Duplicate a question folder with option to change subject"""
    original_folder = get_object_or_404(QuestionFolder, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not ((original_folder.subject.instructor and original_folder.subject.instructor.adviser == request.user.adviser_profile) or 
                   original_folder.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to duplicate this folder.")
                return redirect('folder_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to duplicate folders.")
            return redirect('folder_list')
    
    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        name = request.POST.get('name', '').strip()
        
        if not subject_id or not name:
            messages.error(request, 'Subject and folder name are required.')
            return redirect('folder_list')
        
        try:
            subject = Subject.objects.get(id=int(subject_id))
            
            # Permission check for target subject
            if not request.user.is_superuser:
                if hasattr(request.user, 'adviser_profile'):
                    if not ((subject.instructor and subject.instructor.adviser == request.user.adviser_profile) or 
                           subject.adviser == request.user.adviser_profile):
                        messages.error(request, "You don't have permission to create folders for this subject.")
                        return redirect('folder_list')
                elif not request.user.is_staff:
                    messages.error(request, "You don't have permission to create folders.")
                    return redirect('folder_list')
            
            # Check if folder with same name already exists for this subject
            if QuestionFolder.objects.filter(subject=subject, name=name).exists():
                messages.error(request, f'A folder named "{name}" already exists for {subject.code}.')
                return redirect('folder_list')
            
            # Create duplicated folder
            new_folder = QuestionFolder.objects.create(
                subject=subject,
                name=name,
                description=original_folder.description,
                created_by=request.user,
                is_active=original_folder.is_active,
                timer_enabled=original_folder.timer_enabled,
                time_limit_minutes=original_folder.time_limit_minutes,
                show_answer_feedback=False,
                enable_next_button=False,
                max_attempts=original_folder.max_attempts
            )
            
            # Copy all questions from original folder to new folder
            questions_to_copy = original_folder.questions.all()
            questions_copied = 0
            
            for original_question in questions_to_copy:
                # Create a copy of the question
                new_question = Question.objects.create(
                    subject=subject,  # Use new subject
                    folder=new_folder,
                    question_type=original_question.question_type,
                    difficulty=original_question.difficulty,
                    question_text=original_question.question_text,
                    option_a=original_question.option_a,
                    option_b=original_question.option_b,
                    option_c=original_question.option_c,
                    option_d=original_question.option_d,
                    correct_answer=original_question.correct_answer,
                    checkbox_answers=original_question.checkbox_answers,
                    answer_text=original_question.answer_text,
                    case_sensitive=original_question.case_sensitive,
                    explanation=original_question.explanation,
                    is_active=original_question.is_active,
                    created_by=request.user
                )
                
                # Copy image if it exists
                if original_question.image:
                    try:
                        from django.core.files import File
                        import os
                        
                        # Get the original image file
                        original_image_path = original_question.image.path
                        if os.path.exists(original_image_path):
                            # Open and save a copy of the image
                            with open(original_image_path, 'rb') as img_file:
                                new_question.image.save(
                                    os.path.basename(original_image_path),
                                    File(img_file),
                                    save=True
                                )
                    except Exception as e:
                        # Log error but continue with other questions
                        print(f"Error copying image for question {original_question.id}: {e}")
                
                questions_copied += 1
            
            if questions_copied > 0:
                messages.success(request, f'Folder "{name}" created successfully for {subject.code} with {questions_copied} question(s) copied!')
            else:
                messages.success(request, f'Folder "{name}" created successfully for {subject.code} (no questions to copy)!')
            
            return redirect('folder_list')
            
        except Subject.DoesNotExist:
            messages.error(request, 'Invalid subject selected.')
            return redirect('folder_list')
        except Exception as e:
            messages.error(request, f'Error duplicating folder: {str(e)}')
            return redirect('folder_list')
    
    return redirect('folder_list')


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_shuffle_questions(request, pk):
    """Shuffle questions for each student enrolled in the subject"""
    import random
    from django.db import transaction
    
    folder = get_object_or_404(QuestionFolder, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not ((folder.subject.instructor and folder.subject.instructor.adviser == request.user.adviser_profile) or 
                   folder.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to shuffle questions for this folder.")
                return redirect('folder_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to shuffle questions.")
            return redirect('folder_list')
    
    if request.method == 'POST':
        try:
            # Get all questions in this folder
            questions = list(folder.questions.filter(is_active=True).order_by('id'))
            
            if len(questions) < 2:
                messages.warning(request, f'Folder "{folder.name}" needs at least 2 active questions to shuffle.')
                return redirect('folder_list')
            
            # Get all students enrolled in this subject
            enrolled_students = StudentSubject.objects.filter(
                subject=folder.subject
            ).select_related('student').values_list('student', flat=True).distinct()
            
            student_count = len(enrolled_students)
            
            if student_count == 0:
                messages.warning(request, f'No students enrolled in {folder.subject.code}. Questions cannot be shuffled.')
                return redirect('folder_list')
            
            # Create shuffled question order for each student
            # Store in StudentQuestionOrder model (we'll need to create this)
            from django.utils import timezone
            
            with transaction.atomic():
                # Delete existing shuffle orders for this folder
                StudentQuestionOrder.objects.filter(folder=folder).delete()
                
                # Create new shuffle orders for each enrolled student
                for student_id in enrolled_students:
                    # Create a unique shuffle for this student
                    shuffled_questions = questions.copy()
                    random.shuffle(shuffled_questions)
                    
                    # Save the order
                    for position, question in enumerate(shuffled_questions, start=1):
                        StudentQuestionOrder.objects.create(
                            student_id=student_id,
                            folder=folder,
                            question=question,
                            position=position,
                            created_at=timezone.now()
                        )
            
            messages.success(
                request, 
                f'Successfully shuffled {len(questions)} questions for {student_count} enrolled student(s) in {folder.subject.code} - {folder.name}!'
            )
            
        except Exception as e:
            messages.error(request, f'Error shuffling questions: {str(e)}')
            return redirect('folder_list')
    
    return redirect('folder_list')


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_download_scores_pdf(request, pk):
    """Download PDF of student quiz answers and scores for a folder"""
    from django.http import HttpResponse
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib import colors
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from django.db.models import Count, Case, When, IntegerField, Avg
    
    folder = get_object_or_404(QuestionFolder, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not ((folder.subject.instructor and folder.subject.instructor.adviser == request.user.adviser_profile) or 
                   folder.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to download scores for this folder.")
                return redirect('folder_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to download folder scores.")
            return redirect('folder_list')
    
    # Get all questions in this folder
    questions = folder.questions.filter(is_active=True).order_by('created_at')
    
    if not questions.exists():
        messages.warning(request, f'No questions found in folder "{folder.name}".')
        return redirect('folder_list')

    # Only include students who submitted quiz answers for this folder
    submitted_student_ids = QuizAttempt.objects.filter(
        folder=folder,
        subject=folder.subject,
        attempt_count__gt=0,
        total_questions_answered__gt=0,
    ).values_list('student_id', flat=True).distinct()

    if not submitted_student_ids.exists():
        messages.warning(request, f'No submitted answers found for folder "{folder.name}".')
        return redirect('folder_list')
    
    # Get all game sessions for questions in this folder
    question_ids = questions.values_list('id', flat=True)
    game_sessions = GameSession.objects.filter(
        question_id__in=question_ids,
        student_id__in=submitted_student_ids,
    ).select_related('student', 'question', 'subject').order_by('student__name', 'answered_at')
    
    # Calculate student performance from game sessions
    student_stats_from_games = game_sessions.values(
        'student__id', 'student__name', 'student__rfid_id'
    ).annotate(
        total_attempts=Count('id'),
        correct_count=Count(Case(When(is_correct=True, then=1), output_field=IntegerField())),
        wrong_count=Count(Case(When(is_correct=False, then=1), output_field=IntegerField())),
        avg_time=Avg('time_taken_seconds'),
    ).order_by('student__name')
    
    # Get all violation counts for this folder
    # Try to get violations by folder first, then fallback to subject if folder is not set
    from django.db.models import Sum
    violation_stats = QuizViolation.objects.filter(
        (Q(folder=folder) | (Q(folder__isnull=True) & Q(subject=folder.subject))) &
        Q(student_id__in=submitted_student_ids)
    ).values('student__id', 'student__name', 'student__rfid_id', 'violation_type').annotate(
        total_count=Sum('violation_count')
    )
    
    # Create dictionaries for quick lookup
    violation_dict = {}
    student_dict = {}
    
    # Process violations and collect unique students
    for v in violation_stats:
        student_id = v['student__id']
        v_type = v['violation_type']
        
        # Store student info
        if student_id not in student_dict:
            student_dict[student_id] = {
                'student__id': student_id,
                'student__name': v['student__name'],
                'student__rfid_id': v['student__rfid_id'],
                'total_attempts': 0,
                'correct_count': 0,
                'wrong_count': 0,
                'avg_time': 0,
                'accuracy': 0,
                'score': f"0/{questions.count()}",
                'tab_switches': 0,
                'screenshots': 0,
                'penalty_points': 0,
                'final_score': 0
            }
        
        # Store violation counts
        if student_id not in violation_dict:
            violation_dict[student_id] = {'tab_switch': 0, 'screenshot': 0}
        if v_type == 'tab_switch':
            violation_dict[student_id]['tab_switch'] = v['total_count']
        elif v_type == 'screenshot':
            violation_dict[student_id]['screenshot'] = v['total_count']
    
    # Update violation counts in student_dict
    for student_id, violations in violation_dict.items():
        if student_id in student_dict:
            student_dict[student_id]['tab_switches'] = violations['tab_switch']
            student_dict[student_id]['screenshots'] = violations['screenshot']
    
    # Process game session stats and merge with student_dict
    for stat in student_stats_from_games:
        student_id = stat['student__id']
        
        if student_id not in student_dict:
            student_dict[student_id] = {
                'student__id': student_id,
                'student__name': stat['student__name'],
                'student__rfid_id': stat['student__rfid_id'],
                'tab_switches': 0,
                'screenshots': 0,
                'penalty_points': 0,
                'final_score': 0
            }
        
        # Calculate unique questions answered correctly
        unique_correct = game_sessions.filter(
            student__id=student_id,
            is_correct=True
        ).values('question_id').distinct().count()
        
        # Update with game stats
        # Exam scoring: 1 point per unique correct question
        if stat['total_attempts'] > 0:
            accuracy = round((stat['correct_count'] / stat['total_attempts']) * 100, 1)
        else:
            accuracy = 0
        
        # Get violation counts for this student (preserve existing or default to 0)
        tab_switches = violation_dict.get(student_id, {}).get('tab_switch', 0)
        screenshots = violation_dict.get(student_id, {}).get('screenshot', 0)
        
        # Calculate penalty: each tab switch = -3 points
        penalty_points = tab_switches * 3
        final_score = max(0, unique_correct - penalty_points)  # Score after penalty, minimum 0
            
        student_dict[student_id].update({
            'total_attempts': stat['total_attempts'],
            'correct_count': stat['correct_count'],
            'wrong_count': stat['wrong_count'],
            'avg_time': round(stat['avg_time'], 1) if stat['avg_time'] else 0,
            'accuracy': accuracy,
            'score': f"{unique_correct}/{questions.count()}",  # Exam score: unique correct questions / total questions
            'tab_switches': tab_switches,
            'screenshots': screenshots,
            'penalty_points': penalty_points,
            'final_score': final_score
        })
    
    # Convert to list and sort by student name
    student_stats = sorted(student_dict.values(), key=lambda x: x['student__name'])
    
    # Create PDF
    response = HttpResponse(content_type='application/pdf')
    filename = f"{folder.subject.code}_{folder.name}_Scores.pdf".replace(' ', '_')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Create document
    doc = SimpleDocTemplate(response, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    elements = []
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1a237e'),
        spaceAfter=12,
        alignment=TA_CENTER,
    )
    
    subtitle_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Normal'],
        fontSize=12,
        textColor=colors.HexColor('#424242'),
        spaceAfter=6,
        alignment=TA_CENTER,
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=14,
        textColor=colors.HexColor('#1a237e'),
        spaceAfter=10,
        spaceBefore=15,
    )
    
    # Title
    elements.append(Paragraph(f"Quiz Score Report", title_style))
    elements.append(Paragraph(f"{folder.subject.code} - {folder.subject.name}", subtitle_style))
    elements.append(Paragraph(f"Folder: {folder.name}", subtitle_style))
    elements.append(Paragraph(f"Generated: {timezone.now().strftime('%B %d, %Y %I:%M %p')}", subtitle_style))
    elements.append(Spacer(1, 0.3*inch))
    
    # Summary Statistics
    total_students = len(student_stats)
    total_questions = questions.count()
    total_attempts = game_sessions.count()
    
    # Calculate total violations
    total_tab_switches = sum(stat['tab_switches'] for stat in student_stats)
    total_screenshots = sum(stat['screenshots'] for stat in student_stats)
    
    elements.append(Paragraph("Summary Statistics", heading_style))
    summary_data = [
        ['Total Questions', str(total_questions)],
        ['Total Students', str(total_students)],
        ['Total Attempts', str(total_attempts)],
        ['Total Tab Switches', str(total_tab_switches)],
        ['Total Screenshots', str(total_screenshots)],
    ]
    
    summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e3f2fd')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        # Highlight violation rows if they exist
        ('TEXTCOLOR', (1, 3), (1, 4), colors.red if (total_tab_switches > 0 or total_screenshots > 0) else colors.black),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 0.3*inch))
    
    # Student Scores Table
    if student_stats:
        elements.append(Paragraph("Student Performance", heading_style))
        
        score_data = [['#', 'Student Name', 'RFID ID', 'Score', 'Tab Switches', 'Penalty', 'Final Score']]
        
        for idx, stat in enumerate(student_stats, 1):
            score_data.append([
                str(idx),
                stat['student__name'],
                stat['student__rfid_id'] or 'N/A',
                stat['score'],
                str(stat['tab_switches']),
                f"-{stat['penalty_points']}",
                str(stat['final_score']),
            ])
        
        score_table = Table(score_data, colWidths=[0.4*inch, 2.2*inch, 1.0*inch, 0.9*inch, 1.0*inch, 0.8*inch, 1.0*inch])
        score_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a237e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            # Highlight violations and penalties in red
            ('TEXTCOLOR', (4, 1), (4, -1), colors.red),  # Tab switches column
            ('TEXTCOLOR', (5, 1), (5, -1), colors.red),  # Penalty column
            ('FONTNAME', (6, 1), (6, -1), 'Helvetica-Bold'),  # Final score column bold
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        elements.append(score_table)
        elements.append(PageBreak())
    
    # Detailed Question Analysis
    elements.append(Paragraph("Detailed Question Analysis", heading_style))
    
    for idx, question in enumerate(questions, 1):
        q_sessions = game_sessions.filter(question=question)
        q_total = q_sessions.count()
        q_correct = q_sessions.filter(is_correct=True).count()
        q_wrong = q_total - q_correct
        q_accuracy = round((q_correct / q_total * 100), 1) if q_total > 0 else 0
        
        # Question header
        q_text = f"Q{idx}. {question.question_text[:100]}..."
        if len(question.question_text) <= 100:
            q_text = f"Q{idx}. {question.question_text}"
        
        elements.append(Spacer(1, 0.15*inch))
        elements.append(Paragraph(q_text, styles['Normal']))
        elements.append(Spacer(1, 0.05*inch))
        
        # Question stats
        q_stats_data = [
            ['Correct Answer', f'{question.correct_answer}', 'Total Attempts', str(q_total)],
            ['Correct', str(q_correct), 'Wrong', str(q_wrong)],
            ['Accuracy', f'{q_accuracy}%', 'Difficulty', question.get_difficulty_display()],
        ]
        
        q_stats_table = Table(q_stats_data, colWidths=[1.5*inch, 1.5*inch, 1.5*inch, 1.5*inch])
        q_stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e3f2fd')),
            ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#e3f2fd')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        elements.append(q_stats_table)
    
    # Build PDF
    doc.build(elements)
    
    return response


@login_required
def get_folders_by_subject_api(request):
    """API endpoint to get folders for a specific subject"""
    subject_id = request.GET.get('subject')
    
    if not subject_id:
        return JsonResponse({'folders': []})
    
    try:
        # Filter folders by subject and user permissions
        folders_qs = QuestionFolder.objects.filter(
            subject_id=subject_id,
            is_active=True
        )
        
        # Apply permission filtering
        if not request.user.is_superuser:
            if hasattr(request.user, 'adviser_profile'):
                folders_qs = folders_qs.filter(
                    Q(subject__instructor__adviser=request.user.adviser_profile) |
                    Q(subject__adviser=request.user.adviser_profile)
                )
            elif not request.user.is_staff:
                folders_qs = folders_qs.none()
        
        folders = list(folders_qs.values('id', 'name').order_by('name'))
        return JsonResponse({'folders': folders})
        
    except Exception as e:
        return JsonResponse({'folders': [], 'error': str(e)})


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def get_questions_by_folder_api(request):
    """API endpoint to get questions for a specific subject/folder"""
    subject_id = request.GET.get('subject')
    folder_id = request.GET.get('folder')
    
    if not subject_id:
        return JsonResponse({'questions': []})
    
    try:
        # Build query for questions
        questions_qs = Question.objects.filter(subject_id=subject_id).select_related('created_by')
        
        # Filter by folder
        if folder_id and folder_id != '':
            questions_qs = questions_qs.filter(folder_id=folder_id)
        else:
            # No folder selected - show questions without folder for this subject
            questions_qs = questions_qs.filter(folder__isnull=True)
        
        # Apply permission filtering
        if not request.user.is_superuser:
            if hasattr(request.user, 'adviser_profile'):
                questions_qs = questions_qs.filter(
                    Q(subject__instructor__adviser=request.user.adviser_profile) |
                    Q(subject__adviser=request.user.adviser_profile)
                )
            elif not request.user.is_staff:
                questions_qs = questions_qs.none()
        
        # Get question data
        questions = []
        for q in questions_qs.order_by('-created_at')[:50]:  # Limit to 50 most recent
            questions.append({
                'id': q.id,
                'question_text': q.question_text[:100] + '...' if len(q.question_text) > 100 else q.question_text,
                'question_type': q.get_question_type_display(),
                'is_active': q.is_active,
                'created_by': q.created_by.username if q.created_by else 'Unknown',
                'created_at': q.created_at.strftime('%Y-%m-%d %H:%M') if q.created_at else ''
            })
        
        return JsonResponse({
            'questions': questions,
            'count': questions_qs.count()
        })
        
    except Exception as e:
        return JsonResponse({'questions': [], 'error': str(e), 'count': 0})


@login_required
def dino_game_subjects_api(request):
    """API endpoint to get subjects by semester for the quiz game"""
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return JsonResponse({'error': 'Student profile not found'}, status=403)
    
    # Get system settings for default academic year
    settings_obj = get_cached_settings()
    academic_year_default = settings_obj.current_academic_year or '2025-2026'
    
    # Determine semester default based on current date
    try:
        start = settings_obj.semester_start_date
        end = settings_obj.semester_end_date
        today_date = timezone.now().date()
        midpoint = start + (end - start) / 2
        semester_default = '1st Semester' if today_date <= midpoint else '2nd Semester'
    except Exception:
        semester_default = '1st Semester'
    
    academic_year = request.GET.get('academic_year', academic_year_default)
    semester = request.GET.get('semester', semester_default)
    
    # Get only subjects the student is enrolled in
    enrolled_subject_ids = StudentSubject.objects.filter(
        student=student,
        academic_year=academic_year,
        semester=semester
    ).values_list('subject_id', flat=True)
    
    # Get enrolled subjects that are active
    enrolled_subjects = Subject.objects.filter(
        id__in=enrolled_subject_ids,
        is_active=True
    ).order_by('code')
    
    # Build subject list with quiz counts
    subjects = []
    for subject in enrolled_subjects:
        # Count available questions for this subject
        quiz_count = Question.objects.filter(
            subject=subject,
            is_active=True
        ).count()
        
        subjects.append({
            'id': subject.id,
            'code': subject.code,
            'name': subject.name,
            'semester': subject.semester,
            'quiz_count': quiz_count,
        })
    
    # Get folders for enrolled subjects
    folders = QuestionFolder.objects.filter(
        is_active=True,
        subject__is_active=True,
        subject_id__in=enrolled_subject_ids
    ).select_related('subject').order_by('subject__code', 'name')
    
    # Build folders data with attempts information
    folders_data = []
    for folder in folders:
        # Count quiz questions in this folder
        quiz_count = folder.questions.filter(is_active=True).count()
        
        # Get questions in this folder
        question_ids = folder.questions.filter(is_active=True).values_list('id', flat=True)
        
        # Count how many questions the student has attempted from this folder
        attempts_used = 0
        if question_ids:
            attempts_used = GameSession.objects.filter(
                student=student,
                question_id__in=question_ids
            ).values('question_id').distinct().count()
        
        # Calculate attempts remaining
        attempts_remaining = None
        if folder.max_attempts > 0:
            attempts_remaining = max(0, folder.max_attempts - attempts_used)
        
        folders_data.append({
            'id': folder.id,
            'name': folder.name,
            'subject_id': folder.subject.id,
            'subject_code': folder.subject.code,
            'description': folder.description,
            'timer_enabled': folder.timer_enabled,
            'show_answer_feedback': folder.show_answer_feedback,
            'enable_next_button': folder.enable_next_button,
            'max_attempts': folder.max_attempts,
            'attempts_used': attempts_used,
            'attempts_remaining': attempts_remaining,
            'quiz_count': quiz_count,
        })
    
    return JsonResponse({
        'subjects': subjects,
        'folders': folders_data,
    })


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_attempts_api(request, pk):
    """API endpoint to get student attempts for a specific folder"""
    from django.db.models import Count, Case, When, IntegerField
    
    folder = get_object_or_404(QuestionFolder, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not ((folder.subject.instructor and folder.subject.instructor.adviser == request.user.adviser_profile) or 
                   folder.subject.adviser == request.user.adviser_profile):
                return JsonResponse({'error': 'Permission denied'}, status=403)
        elif not request.user.is_staff:
            return JsonResponse({'error': 'Permission denied'}, status=403)
    
    # Get all questions in this folder
    question_ids = folder.questions.filter(is_active=True).values_list('id', flat=True)
    total_questions = len(question_ids)
    
    # Get game sessions for questions in this folder
    game_sessions = GameSession.objects.filter(
        question_id__in=question_ids
    ).select_related('student')
    
    # Calculate student attempts
    student_attempts = game_sessions.values(
        'student__id', 'student__name', 'student__rfid_id'
    ).annotate(
        total_attempts=Count('id'),
        correct_count=Count(Case(When(is_correct=True, then=1), output_field=IntegerField())),
        wrong_count=Count(Case(When(is_correct=False, then=1), output_field=IntegerField())),
    ).order_by('-total_attempts', 'student__name')
    
    # Calculate statistics
    students_data = []
    for attempt in student_attempts:
        student_id = attempt['student__id']
        
        # Get unique questions answered correctly by this student
        unique_correct = game_sessions.filter(
            student__id=student_id,
            is_correct=True
        ).values('question_id').distinct().count()
        
        # Get violation counts for this student
        student_violations = QuizViolation.objects.filter(
            Q(folder=folder) | (Q(folder__isnull=True) & Q(subject=folder.subject)),
            student__id=student_id
        ).values('violation_type').annotate(total=Sum('violation_count'))
        
        tab_switches = 0
        screenshots = 0
        for v in student_violations:
            if v['violation_type'] == 'tab_switch':
                tab_switches = v['total'] or 0
            elif v['violation_type'] == 'screenshot':
                screenshots = v['total'] or 0
        
        # Calculate penalty: each tab switch = -3 points
        penalty_points = tab_switches * 3
        
        # Calculate accuracy based on total attempts
        accuracy = 0
        if attempt['total_attempts'] > 0:
            accuracy = round((attempt['correct_count'] / attempt['total_attempts']) * 100, 1)
        
        students_data.append({
            'student_id': student_id,
            'student_name': attempt['student__name'],
            'rfid_id': attempt['student__rfid_id'] or 'N/A',
            'total_attempts': attempt['total_attempts'],
            'correct': attempt['correct_count'],
            'wrong': attempt['wrong_count'],
            'accuracy': accuracy,
            'score': f"{unique_correct}/{total_questions}",
            'tab_switches': tab_switches,
            'screenshots': screenshots,
            'penalty_points': penalty_points,
            'final_score': max(0, unique_correct - penalty_points)  # Score after penalty, minimum 0
        })
    
    return JsonResponse({
        'folder_name': folder.name,
        'subject_code': folder.subject.code,
        'subject_name': folder.subject.name,
        'total_questions': total_questions,
        'total_students': len(students_data),
        'students': students_data
    })


@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_edit_all_questions(request, pk):
    """Edit all questions in a folder - display all questions for easy editing"""
    folder = get_object_or_404(QuestionFolder, pk=pk)
    
    # Permission check
    if not request.user.is_superuser:
        if hasattr(request.user, 'adviser_profile'):
            if not ((folder.subject.instructor and folder.subject.instructor.adviser == request.user.adviser_profile) or 
                   folder.subject.adviser == request.user.adviser_profile):
                messages.error(request, "You don't have permission to edit questions in this folder.")
                return redirect('folder_list')
        elif not request.user.is_staff:
            messages.error(request, "You don't have permission to edit questions.")
            return redirect('folder_list')
    
    # Get all questions in this folder ordered by creation
    questions = folder.questions.select_related('subject', 'created_by').order_by('created_at')
    
    context = {
        'folder': folder,
        'questions': questions,
        'total_questions': questions.count(),
    }
    
    return render(request, 'attendance/folder_edit_all_questions.html', context)
