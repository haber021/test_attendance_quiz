"""
Optimized View Helpers
Helper functions to make views faster and more efficient
"""
from django.http import JsonResponse
from django.db.models import Prefetch
from django.core.cache import cache
from functools import wraps
import hashlib
import json
from .request_optimization import (
    QueryOptimizer,
    cached_response,
    RequestPerformanceMonitor,
    async_task,
    get_task_result,
    RequestThrottler,
    compress_json_response
)


# ============================================================================
# Quick Access Decorators for Views
# ============================================================================

def optimized_view(cache_timeout=300):
    """
    Decorator to automatically optimize views
    - Monitors performance
    - Caches responses
    - Handles errors gracefully
    
    Usage:
        @optimized_view(cache_timeout=60)
        def my_view(request):
            return JsonResponse({'data': 'value'})
    """
    def decorator(view_func):
        # Apply performance monitoring
        view_func = RequestPerformanceMonitor()(view_func)
        
        # Apply caching for GET requests
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.method == 'GET' and cache_timeout > 0:
                # Generate cache key
                cache_key = f"view:{view_func.__name__}:{request.path}:{request.GET.urlencode()}"
                cached_response = cache.get(cache_key)
                
                if cached_response:
                    return cached_response
                
                response = view_func(request, *args, **kwargs)
                
                if response.status_code == 200:
                    cache.set(cache_key, response, cache_timeout)
                
                return response
            else:
                return view_func(request, *args, **kwargs)
        
        return wrapper
    return decorator


def throttled_view(rate='100/minute'):
    """
    Decorator to throttle view requests
    
    Usage:
        @throttled_view(rate='50/minute')
        def my_api_view(request):
            return JsonResponse({'status': 'ok'})
    """
    return RequestThrottler(rate=rate)


# ============================================================================
# Optimized Query Helpers
# ============================================================================

def optimize_student_query(queryset):
    """
    Optimize Student queryset with common related fields
    Reduces database queries significantly
    """
    return QueryOptimizer.optimize_queryset(
        queryset,
        select_related=['course', 'section', 'adviser'],
        prefetch_related=['studentsubject_set', 'attendance_set']
    )


def optimize_attendance_query(queryset):
    """
    Optimize Attendance queryset with common related fields
    """
    return QueryOptimizer.optimize_queryset(
        queryset,
        select_related=['student', 'subject', 'student__course', 'student__section'],
        prefetch_related=[]
    )


def optimize_subject_query(queryset):
    """
    Optimize Subject queryset with common related fields
    """
    return QueryOptimizer.optimize_queryset(
        queryset,
        select_related=['course', 'instructor', 'adviser'],
        prefetch_related=['subjectschedule_set', 'studentsubject_set']
    )


# ============================================================================
# Cache Helpers
# ============================================================================

def cache_queryset(cache_key, queryset, timeout=300):
    """
    Cache a queryset result
    
    Args:
        cache_key: Unique identifier for cache
        queryset: Django queryset to cache
        timeout: Cache timeout in seconds
    
    Returns:
        Cached or fresh queryset data
    """
    cached_data = cache.get(cache_key)
    if cached_data is not None:
        return cached_data
    
    # Evaluate queryset and cache it
    data = list(queryset)
    cache.set(cache_key, data, timeout)
    return data


def invalidate_cache_pattern(pattern):
    """
    Invalidate all cache keys matching a pattern
    
    Args:
        pattern: String pattern to match (e.g., 'student:*', 'attendance:*')
    """
    # Note: This is a simplified version
    # For production, consider using Redis with pattern matching
    cache.delete_pattern(pattern) if hasattr(cache, 'delete_pattern') else None


# ============================================================================
# Batch Operation Helpers
# ============================================================================

def batch_create_records(model_class, records_data, batch_size=100):
    """
    Efficiently create multiple records in batches
    
    Args:
        model_class: Django model class
        records_data: List of dicts with record data
        batch_size: Number of records per batch
    
    Returns:
        List of created instances
    """
    instances = [model_class(**data) for data in records_data]
    return QueryOptimizer.bulk_create_optimized(model_class, instances, batch_size)


def batch_update_records(instances, fields, batch_size=100):
    """
    Efficiently update multiple records in batches
    
    Args:
        instances: List of model instances to update
        fields: List of field names to update
        batch_size: Number of records per batch
    """
    QueryOptimizer.bulk_update_optimized(instances, fields, batch_size)


# ============================================================================
# Async Task Helpers
# ============================================================================

def process_heavy_task_async(task_func, *args, **kwargs):
    """
    Process a heavy task asynchronously
    
    Args:
        task_func: Function to run asynchronously
        *args, **kwargs: Arguments to pass to function
    
    Returns:
        dict with task_id for checking status later
    """
    wrapped_task = async_task(task_func)
    return wrapped_task(*args, **kwargs)


def check_async_task_status(task_id):
    """
    Check the status of an async task
    
    Args:
        task_id: Task ID from process_heavy_task_async
    
    Returns:
        dict with 'status' and optional 'result'
    """
    return get_task_result(task_id)


# ============================================================================
# Response Helpers
# ============================================================================

def optimized_json_response(data, compress=True, cache_timeout=0):
    """
    Create an optimized JSON response
    
    Args:
        data: Dictionary to return as JSON
        compress: Whether to compress large responses
        cache_timeout: Cache timeout for client-side caching
    
    Returns:
        JsonResponse with optimizations
    """
    if compress and len(str(data)) > 1024:
        response = compress_json_response(data)
    else:
        response = JsonResponse(data)
    
    if cache_timeout > 0:
        response['Cache-Control'] = f'public, max-age={cache_timeout}'
    
    return response


def paginated_response(queryset, page_number, per_page=25):
    """
    Create a paginated JSON response
    
    Args:
        queryset: Django queryset to paginate
        page_number: Current page number
        per_page: Items per page
    
    Returns:
        dict with paginated data
    """
    from django.core.paginator import Paginator, EmptyPage
    
    paginator = Paginator(queryset, per_page)
    
    try:
        page = paginator.get_page(page_number)
    except EmptyPage:
        page = paginator.get_page(1)
    
    return {
        'items': list(page.object_list.values()),
        'page': page.number,
        'total_pages': paginator.num_pages,
        'total_items': paginator.count,
        'has_next': page.has_next(),
        'has_previous': page.has_previous(),
    }


# ============================================================================
# Database Query Optimization Helpers
# ============================================================================

def get_or_cache(cache_key, get_func, timeout=300):
    """
    Get data from cache or execute function and cache result
    
    Args:
        cache_key: Cache key
        get_func: Function to get data if not cached
        timeout: Cache timeout in seconds
    
    Returns:
        Cached or fresh data
    """
    data = cache.get(cache_key)
    if data is None:
        data = get_func()
        cache.set(cache_key, data, timeout)
    return data


def count_with_cache(queryset, cache_key=None, timeout=60):
    """
    Get queryset count with caching
    
    Args:
        queryset: Django queryset
        cache_key: Optional cache key (auto-generated if not provided)
        timeout: Cache timeout in seconds
    
    Returns:
        Count of items
    """
    if cache_key is None:
        cache_key = f'count:{queryset.model.__name__}:{hash(str(queryset.query))}'
    
    return get_or_cache(cache_key, lambda: queryset.count(), timeout)


# ============================================================================
# Request Optimization Helpers
# ============================================================================

def optimize_post_data(request):
    """
    Optimize POST data handling
    Parse JSON efficiently and handle large payloads
    
    Args:
        request: Django request object
    
    Returns:
        Parsed POST data
    """
    if request.content_type == 'application/json':
        try:
            return json.loads(request.body)
        except json.JSONDecodeError:
            return {}
    return request.POST.dict()


def batch_process_items(items, process_func, batch_size=50):
    """
    Process items in batches to avoid memory issues
    
    Args:
        items: List of items to process
        process_func: Function to process each batch
        batch_size: Size of each batch
    
    Returns:
        List of all processed results
    """
    results = []
    for i in range(0, len(items), batch_size):
        batch = items[i:i + batch_size]
        batch_results = process_func(batch)
        results.extend(batch_results)
    return results


# ============================================================================
# Export these for easy import
# ============================================================================
__all__ = [
    'optimized_view',
    'throttled_view',
    'optimize_student_query',
    'optimize_attendance_query',
    'optimize_subject_query',
    'cache_queryset',
    'invalidate_cache_pattern',
    'batch_create_records',
    'batch_update_records',
    'process_heavy_task_async',
    'check_async_task_status',
    'optimized_json_response',
    'paginated_response',
    'get_or_cache',
    'count_with_cache',
    'optimize_post_data',
    'batch_process_items',
]
