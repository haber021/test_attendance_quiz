"""
Custom middleware for mobile connection optimization and request handling
"""
from django.utils.deprecation import MiddlewareMixin
from django.contrib.sessions.exceptions import SessionInterrupted
from django.contrib.sessions.middleware import SessionMiddleware as DjangoSessionMiddleware
from django.shortcuts import redirect
from django.utils import timezone
from django.db import connection, reset_queries
from django.conf import settings
from django.http import HttpResponse
import time
import logging

logger = logging.getLogger(__name__)

try:
    from attendance.models import SystemSettings, Attendance
except Exception:
    SystemSettings = None
    Attendance = None


class ConnectionErrorHandlingMiddleware(MiddlewareMixin):
    """
    Middleware to handle connection errors (broken pipes, resets) gracefully.
    
    This catches connection errors that might occur during request/response
    processing and prevents them from crashing the server or polluting logs.
    
    Common scenarios:
    - User closes browser before response completes
    - Network timeout
    - Mobile device switches networks
    - Tab/window closed during page load
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.error_stats = {
            'broken_pipe': 0,
            'connection_reset': 0,
            'connection_aborted': 0,
        }
        super().__init__(get_response)
    
    def process_exception(self, request, exception):
        """Handle connection-related exceptions"""
        
        # Check if it's a connection error
        if isinstance(exception, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            error_type = type(exception).__name__
            
            # Update statistics
            if isinstance(exception, BrokenPipeError):
                self.error_stats['broken_pipe'] += 1
            elif isinstance(exception, ConnectionResetError):
                self.error_stats['connection_reset'] += 1
            elif isinstance(exception, ConnectionAbortedError):
                self.error_stats['connection_aborted'] += 1
            
            # Log at DEBUG level (not an error, expected behavior)
            client_ip = request.META.get('REMOTE_ADDR', 'unknown')
            user_agent = request.META.get('HTTP_USER_AGENT', 'unknown')[:100]
            
            logger.debug(
                f"{error_type} from {client_ip} | "
                f"Path: {request.path} | "
                f"Method: {request.method} | "
                f"User-Agent: {user_agent} | "
                f"Total stats: {self.error_stats}"
            )
            
            # Return empty response (client already disconnected anyway)
            # Status code doesn't matter since client won't receive it
            return HttpResponse('', status=200)
        
        # Let other exceptions propagate normally
        return None


class SessionMiddleware(DjangoSessionMiddleware):
    """
    Custom SessionMiddleware that handles SessionInterrupted exceptions gracefully.
    This occurs when a session is deleted while a request is being processed
    (e.g., user logs out in another tab/window).
    """
    
    def process_response(self, request, response):
        try:
            # Call parent's process_response which may raise SessionInterrupted
            return super().process_response(request, response)
        except SessionInterrupted:
            # Session was deleted during request processing
            # If user was authenticated, clear them and redirect to login
            if hasattr(request, 'user') and request.user.is_authenticated:
                from django.contrib.auth import logout

                # Store user type BEFORE logout (after logout, user becomes AnonymousUser)
                is_student = hasattr(request.user, 'student_profile')

                logout(request)

                # Return redirect to appropriate login page based on stored user type
                if is_student:
                    return redirect('student_login')
                else:
                    return redirect('login')
            # Return a redirect to login instead of raising the exception
            return redirect('login')


class MobileOptimizationMiddleware(MiddlewareMixin):
    """
    Enhanced middleware to optimize responses for mobile and network connections
    Adds cache headers, compression hints, and connection optimization for faster access
    """
    
    def process_request(self, request):
        # Log connection information for debugging (optional)
        # request.connection_host = request.get_host()
        # request.is_mobile = self._is_mobile_device(request)
        return None
    
    def _is_mobile_device(self, request):
        """Detect if the request is from a mobile device"""
        user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        mobile_keywords = ['mobile', 'android', 'iphone', 'ipad', 'tablet', 'windows phone']
        return any(keyword in user_agent for keyword in mobile_keywords)
    
    def process_response(self, request, response):
        # Add cache headers for static-like content (only if not already set)
        if request.path.startswith('/static/') and 'Cache-Control' not in response:
            response['Cache-Control'] = 'public, max-age=3600'
        
        # Note: Connection and Keep-Alive headers are hop-by-hop headers
        # managed by the WSGI server (Gunicorn, uWSGI) in production.
        # Django's development server doesn't allow setting them.
        
        # Add Vary header for proper caching
        if 'Vary' not in response:
            response['Vary'] = 'Accept-Encoding'
        
        # Optimize for mobile and network - add performance headers
        if 'Content-Type' in response:
            content_type = response['Content-Type']
            if 'text/html' in content_type or 'application/json' in content_type:
                # Add security headers if not already present
                if 'X-Content-Type-Options' not in response:
                    response['X-Content-Type-Options'] = 'nosniff'
                if 'X-Frame-Options' not in response:
                    response['X-Frame-Options'] = 'SAMEORIGIN'
                
                # Add resource hints for faster loading
                if 'text/html' in content_type:
                    # DNS prefetch for external resources
                    response['X-DNS-Prefetch-Control'] = 'on'
        
        # Add server timing header for performance monitoring (development only)
        if hasattr(request, '_start_time'):
            import time
            duration = (time.time() - request._start_time) * 1000
            response['Server-Timing'] = f'total;dur={duration:.2f}'
        
        return response


class AcademicYearRolloverMiddleware(MiddlewareMixin):
    """
    Middleware that checks if the academic year end date has passed and,
    if enabled, archives data and rolls to the next academic year.
    Runs once at first request after the end date.
    """

    def process_request(self, request):
        # Guard: models import availability
        if SystemSettings is None or Attendance is None:
            return None

        try:
            settings_obj = SystemSettings.get_settings()
        except Exception:
            return None

        # Only proceed if auto-archive is enabled and dates are configured
        if not getattr(settings_obj, 'auto_archive_on_year_end', False):
            return None

        ay_end = getattr(settings_obj, 'academic_year_end_date', None)
        ay_start = getattr(settings_obj, 'academic_year_start_date', None)
        if not ay_end or not ay_start:
            return None

        today = timezone.now().date()
        # Only run if we've crossed end date and haven't rolled over today
        if today <= ay_end:
            return None

        # Prevent repeated rollover within the same day
        last_rollover = getattr(settings_obj, 'last_rollover_at', None)
        if last_rollover and last_rollover.date() == today:
            return None

        # Archive current year's attendance
        current_year_label = settings_obj.get_current_year_label()
        try:
            now_ts = timezone.now()
            Attendance.objects.filter(academic_year=current_year_label, is_archived=False).update(
                is_archived=True,
                archive_year=current_year_label,
                archived_at=now_ts,
            )
        except Exception:
            # If archiving fails, do not proceed to rollover
            return None

        # Compute next academic year dates and label
        def _add_one_year_safe(d):
            try:
                return d.replace(year=d.year + 1)
            except Exception:
                # Fallback: +365 days
                from datetime import timedelta
                return d + timedelta(days=365)

        next_start = _add_one_year_safe(ay_start)
        next_end = _add_one_year_safe(ay_end)

        try:
            # Derive next label from next_start.year and next_end.year
            next_label = f"{next_start.year}-{next_end.year}"
        except Exception:
            # Fallback: increment parsed current label
            try:
                parts = current_year_label.split('-')
                y1 = int(parts[0]); y2 = int(parts[1])
                next_label = f"{y1+1}-{y2+1}"
            except Exception:
                next_label = current_year_label

        # Persist rollover
        try:
            settings_obj.academic_year_start_date = next_start
            settings_obj.academic_year_end_date = next_end
            settings_obj.current_academic_year = next_label
            settings_obj.last_rollover_at = timezone.now()
            settings_obj.save()
        except Exception:
            # If saving fails, swallow and continue; next request may retry
            return None

        return None


class SemesterRolloverMiddleware(MiddlewareMixin):
    """
    Middleware to archive the just-ended semester's attendance data so
    that current views start fresh at the next semester while keeping
    previous semester accessible.
    """

    def process_request(self, request):
        if SystemSettings is None or Attendance is None:
            return None

        try:
            settings_obj = SystemSettings.get_settings()
        except Exception:
            return None

        sem_end = getattr(settings_obj, 'semester_end_date', None)
        sem_start = getattr(settings_obj, 'semester_start_date', None)
        if not sem_end or not sem_start:
            return None

        today = timezone.now().date()
        # Only run after semester end and not more than once per day
        if today <= sem_end:
            return None

        last_sem_roll = getattr(settings_obj, 'last_semester_rollover_at', None)
        if last_sem_roll and last_sem_roll.date() == today:
            return None

        # Archive attendances within the semester window for the current academic year
        try:
            current_year_label = settings_obj.get_current_year_label()
            now_ts = timezone.now()
            Attendance.objects.filter(
                date__gte=sem_start,
                date__lte=sem_end,
                academic_year=current_year_label,
                is_archived=False,
            ).update(
                is_archived=True,
                archive_year=current_year_label,
                archived_at=now_ts,
            )
        except Exception:
            return None

        # Mark rollover
        try:
            settings_obj.last_semester_rollover_at = timezone.now()
            settings_obj.save()
        except Exception:
            return None

        return None


class RequestOptimizationMiddleware(MiddlewareMixin):
    """
    Middleware to optimize request/response handling for better performance
    - Monitors slow requests
    - Manages database connections
    - Adds performance headers
    - Handles connection pooling
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.slow_threshold = getattr(settings, 'SLOW_REQUEST_THRESHOLD', 1.0)
        super().__init__(get_response)
    
    def process_request(self, request):
        """Mark request start time and initialize tracking"""
        request._start_time = time.time()
        request._initial_queries = len(connection.queries) if settings.DEBUG else 0
        return None
    
    def process_response(self, request, response):
        """Add performance metrics and optimize response"""
        # Calculate request duration
        if hasattr(request, '_start_time'):
            duration = time.time() - request._start_time
            
            # Add performance timing header
            response['X-Request-Time'] = f'{duration:.3f}s'
            
            # Log slow requests
            if duration > self.slow_threshold:
                query_count = 0
                if settings.DEBUG and hasattr(request, '_initial_queries'):
                    query_count = len(connection.queries) - request._initial_queries
                
                logger.warning(
                    f'Slow request: {request.method} {request.path} '
                    f'took {duration:.2f}s with {query_count} queries'
                )
        
        # Close old database connections to prevent connection pool exhaustion
        if not settings.DEBUG:
            from django.db import close_old_connections
            close_old_connections()
        
        # Add cache headers for API responses
        if request.path.startswith('/api/') and response.status_code == 200:
            if 'Cache-Control' not in response:
                # Cache GET requests for 30 seconds
                if request.method == 'GET':
                    response['Cache-Control'] = 'public, max-age=30'
        
        return response


class DatabaseConnectionPoolMiddleware(MiddlewareMixin):
    """
    Middleware to manage database connection pooling efficiently
    Ensures connections are properly closed and reused
    """
    
    def process_request(self, request):
        """Ensure we start with a fresh connection state"""
        if settings.DEBUG:
            # Reset query log in DEBUG mode to prevent memory leak
            reset_queries()
        return None
    
    def process_response(self, request, response):
        """Close old connections after response"""
        from django.db import close_old_connections
        close_old_connections()
        return response
    
    def process_exception(self, request, exception):
        """Close connections on exception"""
        from django.db import close_old_connections
        close_old_connections()
        return None


class ResponseCompressionMiddleware(MiddlewareMixin):
    """
    Middleware to add compression hints for large responses
    Works with GZipMiddleware to optimize data transfer
    """
    
    def process_response(self, request, response):
        """Add compression metadata to help optimize transfer"""
        # Check if response should be compressed
        if hasattr(response, 'content') and len(response.content) > 1024:
            # Add vary header for proper caching with compression
            vary_headers = response.get('Vary', '')
            if 'Accept-Encoding' not in vary_headers:
                if vary_headers:
                    response['Vary'] = f'{vary_headers}, Accept-Encoding'
                else:
                    response['Vary'] = 'Accept-Encoding'
        
        return response


class SingleSignOnMiddleware(MiddlewareMixin):
    """
    Middleware to enforce single sign-on (SSO) for all users.
    Checks if the current session is marked as active in UserActiveSession.
    If not, logs out the user automatically.
    """
    
    def process_request(self, request):
        """Check if user's session is still valid"""
        # Skip if user is not authenticated
        if not hasattr(request, 'user') or not request.user.is_authenticated:
            return None
        
        # Skip for certain paths to avoid infinite redirects
        excluded_paths = ['/login/', '/logout/', '/student-login/', '/static/', '/media/']
        if any(request.path.startswith(path) for path in excluded_paths):
            return None
        
        # Get the session key
        session_key = request.session.session_key
        if not session_key:
            return None
        
        try:
            # Import here to avoid circular import
            from attendance.models import UserActiveSession
            
            # Check if this session is active
            session_exists = UserActiveSession.objects.filter(
                session_key=session_key,
                user=request.user,
                is_active=True
            ).exists()
            
            if not session_exists:
                # Session has been invalidated (user logged in elsewhere)
                from django.contrib.auth import logout
                from django.contrib import messages

                logger.warning(f"Session {session_key[:8]}... for user {request.user.username} is no longer active. Logging out.")

                # Store user type BEFORE logout (after logout, user becomes AnonymousUser)
                is_student = hasattr(request.user, 'student_profile')

                # Clear the session and log out
                logout(request)

                # Add message for the user
                messages.warning(
                    request,
                    "Your account has been logged in from another location. You have been logged out from this session."
                )

                # Redirect to appropriate login page based on stored user type
                if is_student:
                    return redirect('student_login')
                else:
                    return redirect('login')
        
        except Exception as e:
            # Log error but don't interrupt the request
            logger.error(f"Error in SingleSignOnMiddleware: {str(e)}")
        
        return None




