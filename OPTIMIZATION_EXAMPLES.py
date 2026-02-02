"""
Example Usage of Request Optimization Features

This file demonstrates how to use the optimization features in your views
to make POST/GET requests smoother and prevent system delays.
"""

# ============================================================================
# EXAMPLE 1: Optimized List View with Caching
# ============================================================================
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from core.view_helpers import optimized_view, optimize_student_query
from attendance.models import Student

@login_required
@optimized_view(cache_timeout=60)  # Cache for 1 minute
def student_list_optimized(request):
    """
    Optimized student list view
    - Cached responses for faster loading
    - Optimized database queries
    - Performance monitoring
    """
    students = Student.objects.filter(is_active=True)
    students = optimize_student_query(students)  # Reduces DB queries
    
    return render(request, 'attendance/student_list.html', {
        'students': students
    })


# ============================================================================
# EXAMPLE 2: Throttled API Endpoint
# ============================================================================
from django.http import JsonResponse
from core.view_helpers import throttled_view, optimized_json_response

@throttled_view(rate='100/minute')  # Limit to 100 requests per minute
def api_attendance_logs(request):
    """
    API endpoint with rate limiting to prevent system overload
    """
    from attendance.models import Attendance
    
    # Get recent attendance logs
    logs = Attendance.objects.filter(
        is_archived=False
    ).select_related('student', 'subject')[:50]
    
    data = {
        'count': len(logs),
        'logs': [
            {
                'id': log.id,
                'student': log.student.name,
                'subject': log.subject.name,
                'date': str(log.date),
                'time_in': str(log.time_in) if log.time_in else None,
            }
            for log in logs
        ]
    }
    
    # Compress large responses automatically
    return optimized_json_response(data, compress=True)


# ============================================================================
# EXAMPLE 3: Async Heavy Task Processing
# ============================================================================
from core.view_helpers import process_heavy_task_async, check_async_task_status
from django.views.decorators.http import require_http_methods

@require_http_methods(["POST"])
@login_required
def send_bulk_emails_async(request):
    """
    Process bulk email sending asynchronously
    Returns immediately with task ID, processes in background
    """
    def send_emails_task(email_list):
        """Heavy task that runs in background"""
        from attendance.email_utils import send_emails_bulk
        return send_emails_bulk(email_list)
    
    # Get email list from request
    email_list = request.POST.getlist('emails')
    
    # Start async processing
    task_info = process_heavy_task_async(send_emails_task, email_list)
    
    return JsonResponse({
        'success': True,
        'message': 'Email sending started in background',
        'task_id': task_info['task_id'],
        'status_url': f'/api/task-status/{task_info["task_id"]}/'
    })


@require_http_methods(["GET"])
def check_task_status(request, task_id):
    """
    Check the status of an async task
    """
    status = check_async_task_status(task_id)
    return JsonResponse(status)


# ============================================================================
# EXAMPLE 4: Optimized Batch Operations
# ============================================================================
from core.view_helpers import batch_create_records, batch_update_records

@require_http_methods(["POST"])
@login_required
def import_students_optimized(request):
    """
    Import multiple students efficiently using batch operations
    """
    import csv
    from io import StringIO
    from attendance.models import Student, Course
    
    csv_file = request.FILES.get('csv_file')
    if not csv_file:
        return JsonResponse({'error': 'No file provided'}, status=400)
    
    # Parse CSV
    csv_data = csv_file.read().decode('utf-8')
    csv_reader = csv.DictReader(StringIO(csv_data))
    
    # Prepare student data
    students_data = []
    for row in csv_reader:
        course = Course.objects.filter(name=row['course']).first()
        if course:
            students_data.append({
                'student_id': row['student_id'],
                'name': row['name'],
                'email': row['email'],
                'course': course,
                'is_active': True
            })
    
    # Batch create (much faster than creating one by one)
    created_students = batch_create_records(Student, students_data, batch_size=100)
    
    return JsonResponse({
        'success': True,
        'message': f'Successfully imported {len(created_students)} students',
        'count': len(created_students)
    })


# ============================================================================
# EXAMPLE 5: Cached Queryset with Pagination
# ============================================================================
from core.view_helpers import cache_queryset, paginated_response

@login_required
def attendance_logs_cached(request):
    """
    Attendance logs with caching and pagination for better performance
    """
    from attendance.models import Attendance
    
    page = request.GET.get('page', 1)
    
    # Cache the queryset for 2 minutes
    cache_key = f'attendance_logs:page:{page}'
    
    def get_attendance_logs():
        return Attendance.objects.filter(
            is_archived=False
        ).select_related('student', 'subject').order_by('-date', '-time_in')
    
    # Get cached or fresh data
    from core.view_helpers import get_or_cache
    logs = get_or_cache(cache_key, get_attendance_logs, timeout=120)
    
    # Paginate results
    paginated_data = paginated_response(logs, page, per_page=50)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse(paginated_data)
    
    return render(request, 'attendance/logs.html', {
        'logs': paginated_data
    })


# ============================================================================
# EXAMPLE 6: Optimized POST Request Handling
# ============================================================================
from core.view_helpers import optimize_post_data
from django.views.decorators.csrf import csrf_protect

@csrf_protect
@require_http_methods(["POST"])
@login_required
def save_attendance_optimized(request):
    """
    Optimized attendance saving with efficient data handling
    """
    from attendance.models import Attendance, Student, Subject
    from django.utils import timezone
    
    # Efficiently parse POST data (handles both JSON and form data)
    data = optimize_post_data(request)
    
    student_id = data.get('student_id')
    subject_id = data.get('subject_id')
    
    try:
        student = Student.objects.select_related('course').get(
            student_id=student_id
        )
        subject = Subject.objects.select_related('course').get(
            id=subject_id
        )
        
        # Create attendance record
        attendance = Attendance.objects.create(
            student=student,
            subject=subject,
            date=timezone.now().date(),
            time_in=timezone.now().time(),
            status='Present',
            academic_year=student.course.current_year if hasattr(student.course, 'current_year') else '2025-2026'
        )
        
        # Invalidate related caches
        from core.view_helpers import invalidate_cache_pattern
        invalidate_cache_pattern('attendance_logs:*')
        
        return JsonResponse({
            'success': True,
            'message': 'Attendance saved successfully',
            'attendance_id': attendance.id
        })
        
    except Student.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Student not found'
        }, status=404)
    except Subject.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Subject not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


# ============================================================================
# EXAMPLE 7: Database Query Optimization
# ============================================================================
from core.view_helpers import optimize_attendance_query, count_with_cache

@login_required
def dashboard_optimized(request):
    """
    Optimized dashboard with efficient queries and caching
    """
    from attendance.models import Attendance, Student
    from django.db.models import Count
    
    # Optimize queries with select_related and prefetch_related
    recent_attendance = Attendance.objects.filter(
        is_archived=False
    ).select_related('student', 'subject', 'student__course')[:20]
    
    # Use cached count instead of regular count
    total_students = count_with_cache(
        Student.objects.filter(is_active=True),
        cache_key='dashboard:total_students',
        timeout=300  # Cache for 5 minutes
    )
    
    # Get attendance statistics with caching
    def get_stats():
        return {
            'present_today': Attendance.objects.filter(
                date=timezone.now().date(),
                status='Present'
            ).count(),
            'absent_today': Attendance.objects.filter(
                date=timezone.now().date(),
                status='Absent'
            ).count(),
        }
    
    from core.view_helpers import get_or_cache
    stats = get_or_cache('dashboard:today_stats', get_stats, timeout=60)
    
    return render(request, 'attendance/dashboard.html', {
        'recent_attendance': recent_attendance,
        'total_students': total_students,
        'stats': stats
    })


# ============================================================================
# EXAMPLE 8: Batch Processing with Progress Tracking
# ============================================================================
from core.view_helpers import batch_process_items

@require_http_methods(["POST"])
@login_required
def process_large_dataset(request):
    """
    Process large dataset efficiently in batches
    """
    from attendance.models import Attendance
    
    # Get all unprocessed attendance records
    attendance_records = list(Attendance.objects.filter(
        is_archived=False,
        email_sent=False
    ))
    
    def send_batch_emails(batch):
        """Process a batch of attendance records"""
        results = []
        for record in batch:
            try:
                # Send email for each record
                # (simplified example)
                record.email_sent = True
                record.save(update_fields=['email_sent'])
                results.append({'id': record.id, 'success': True})
            except Exception as e:
                results.append({'id': record.id, 'success': False, 'error': str(e)})
        return results
    
    # Process in batches of 50
    all_results = batch_process_items(
        attendance_records,
        send_batch_emails,
        batch_size=50
    )
    
    successful = sum(1 for r in all_results if r['success'])
    
    return JsonResponse({
        'success': True,
        'total_processed': len(all_results),
        'successful': successful,
        'failed': len(all_results) - successful
    })


# ============================================================================
# HOW TO INTEGRATE IN YOUR EXISTING VIEWS
# ============================================================================
"""
To integrate these optimizations in your existing attendance/views.py:

1. Import the helpers at the top of your views.py:
   from core.view_helpers import (
       optimized_view, 
       throttled_view,
       optimize_student_query,
       optimize_attendance_query,
       optimized_json_response,
       cache_queryset
   )

2. Add decorators to existing views:
   @optimized_view(cache_timeout=60)
   def your_existing_view(request):
       # Your existing code
       pass

3. Optimize querysets before using them:
   students = Student.objects.all()
   students = optimize_student_query(students)  # Add this line

4. Use optimized JSON responses:
   # Instead of: return JsonResponse(data)
   return optimized_json_response(data, compress=True)

5. Add throttling to API endpoints:
   @throttled_view(rate='100/minute')
   def your_api_endpoint(request):
       # Your existing code
       pass

6. Use batch operations for bulk inserts/updates:
   # Instead of creating one by one
   for student_data in students_data:
       Student.objects.create(**student_data)
   
   # Use batch create
   batch_create_records(Student, students_data)
"""
