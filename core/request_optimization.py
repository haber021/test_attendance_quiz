"""
Advanced Request Optimization System
Handles POST/GET requests efficiently to prevent system delays
"""
import time
import threading
import queue
from functools import wraps
from django.http import JsonResponse
from django.core.cache import cache
from django.db import connection
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# Request Queue Manager for Heavy Operations
# ============================================================================
class RequestQueueManager:
    """
    Manages a queue of heavy operations to prevent system overload.
    Processes requests in background threads with configurable concurrency.
    """
    def __init__(self, max_workers=3):
        self.max_workers = max_workers
        self.task_queue = queue.Queue()
        self.workers = []
        self.running = False
        self._lock = threading.Lock()
        
    def start(self):
        """Start worker threads"""
        with self._lock:
            if self.running:
                return
            self.running = True
            for i in range(self.max_workers):
                worker = threading.Thread(
                    target=self._worker,
                    name=f"RequestWorker-{i}",
                    daemon=True
                )
                worker.start()
                self.workers.append(worker)
            logger.info(f"Started {self.max_workers} request worker threads")
    
    def _worker(self):
        """Worker thread that processes tasks from the queue"""
        while self.running:
            try:
                task, args, kwargs, callback = self.task_queue.get(timeout=1)
                try:
                    result = task(*args, **kwargs)
                    if callback:
                        callback(result)
                except Exception as e:
                    logger.error(f"Error processing queued task: {e}")
                finally:
                    self.task_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Worker thread error: {e}")
    
    def enqueue(self, task, *args, callback=None, **kwargs):
        """Add a task to the queue"""
        if not self.running:
            self.start()
        self.task_queue.put((task, args, kwargs, callback))
    
    def stop(self):
        """Stop all workers"""
        self.running = False
        self.task_queue.join()


# Global queue manager instance
_queue_manager = None

def get_queue_manager():
    """Get or create the global queue manager"""
    global _queue_manager
    if _queue_manager is None:
        _queue_manager = RequestQueueManager(max_workers=3)
        _queue_manager.start()
    return _queue_manager


# ============================================================================
# Database Query Optimization
# ============================================================================
class QueryOptimizer:
    """
    Utilities for optimizing database queries to reduce response time
    """
    
    @staticmethod
    def optimize_queryset(queryset, select_related=None, prefetch_related=None):
        """
        Apply select_related and prefetch_related to minimize database queries
        
        Args:
            queryset: Django QuerySet to optimize
            select_related: List of fields for select_related
            prefetch_related: List of fields for prefetch_related
        """
        if select_related:
            queryset = queryset.select_related(*select_related)
        if prefetch_related:
            queryset = queryset.prefetch_related(*prefetch_related)
        return queryset
    
    @staticmethod
    def bulk_create_optimized(model_class, instances, batch_size=100):
        """
        Optimized bulk create that handles large datasets efficiently
        """
        if not instances:
            return []
        
        created = []
        for i in range(0, len(instances), batch_size):
            batch = instances[i:i + batch_size]
            created.extend(model_class.objects.bulk_create(batch, batch_size=batch_size))
        return created
    
    @staticmethod
    def bulk_update_optimized(instances, fields, batch_size=100):
        """
        Optimized bulk update for better performance
        """
        if not instances:
            return
        
        model_class = instances[0].__class__
        for i in range(0, len(instances), batch_size):
            batch = instances[i:i + batch_size]
            model_class.objects.bulk_update(batch, fields, batch_size=batch_size)


# ============================================================================
# Response Caching Decorators
# ============================================================================
def cached_response(timeout=300, key_prefix=None, vary_on=None):
    """
    Enhanced caching decorator for view responses
    
    Args:
        timeout: Cache timeout in seconds (default: 5 minutes)
        key_prefix: Custom cache key prefix
        vary_on: Headers to vary cache on (e.g., ['Cookie', 'Accept-Language'])
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Build cache key
            cache_key_parts = [key_prefix or view_func.__name__]
            cache_key_parts.append(request.path)
            cache_key_parts.append(request.method)
            
            if vary_on:
                for header in vary_on:
                    value = request.META.get(f'HTTP_{header.upper().replace("-", "_")}', '')
                    cache_key_parts.append(f"{header}:{value}")
            
            cache_key = ':'.join(cache_key_parts)
            
            # Try to get from cache
            cached_data = cache.get(cache_key)
            if cached_data is not None:
                return cached_data
            
            # Generate response
            response = view_func(request, *args, **kwargs)
            
            # Cache successful responses
            if response.status_code == 200:
                cache.set(cache_key, response, timeout)
            
            return response
        return wrapper
    return decorator


# ============================================================================
# Request Performance Monitor
# ============================================================================
class RequestPerformanceMonitor:
    """
    Monitor and log request performance to identify bottlenecks
    """
    
    def __init__(self):
        self.slow_request_threshold = getattr(settings, 'SLOW_REQUEST_THRESHOLD', 1.0)  # seconds
    
    def __call__(self, view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            start_time = time.time()
            
            # Add start time to request for middleware
            request._start_time = start_time
            
            # Track database queries
            initial_queries = len(connection.queries) if settings.DEBUG else 0
            
            try:
                response = view_func(request, *args, **kwargs)
                return response
            finally:
                # Calculate metrics
                duration = time.time() - start_time
                
                if settings.DEBUG:
                    query_count = len(connection.queries) - initial_queries
                    if duration > self.slow_request_threshold:
                        logger.warning(
                            f"Slow request detected: {request.method} {request.path} "
                            f"took {duration:.2f}s with {query_count} queries"
                        )
        
        return wrapper


# ============================================================================
# Async Request Handler
# ============================================================================
def async_task(task_func):
    """
    Decorator to run a function asynchronously in background
    Returns immediately with a task ID that can be checked later
    """
    @wraps(task_func)
    def wrapper(*args, **kwargs):
        def callback(result):
            # Store result in cache with task_id
            task_id = kwargs.get('task_id')
            if task_id:
                cache.set(f'async_task:{task_id}', result, timeout=3600)
        
        # Generate task ID if not provided
        if 'task_id' not in kwargs:
            import uuid
            kwargs['task_id'] = str(uuid.uuid4())
        
        # Queue the task
        get_queue_manager().enqueue(task_func, *args, callback=callback, **kwargs)
        
        return {'task_id': kwargs['task_id'], 'status': 'queued'}
    
    return wrapper


def get_task_result(task_id):
    """
    Get the result of an async task
    
    Returns:
        dict with 'status' and optional 'result' or 'error'
    """
    result = cache.get(f'async_task:{task_id}')
    if result is None:
        return {'status': 'pending'}
    return {'status': 'completed', 'result': result}


# ============================================================================
# Connection Pool Manager
# ============================================================================
class ConnectionPoolManager:
    """
    Manages database connection pooling for better performance
    """
    
    @staticmethod
    def close_old_connections():
        """Close old database connections to free resources"""
        from django.db import close_old_connections
        close_old_connections()
    
    @staticmethod
    def reset_queries():
        """Reset query log (useful in DEBUG mode)"""
        if settings.DEBUG:
            connection.queries_log.clear()


# ============================================================================
# Request Throttling
# ============================================================================
class RequestThrottler:
    """
    Throttle requests from same user/IP to prevent system overload
    """
    
    def __init__(self, rate='100/minute', key_func=None):
        """
        Args:
            rate: String like '100/minute', '50/hour', '1000/day'
            key_func: Function to generate throttle key from request
        """
        self.rate = rate
        self.key_func = key_func or self._default_key_func
        self._parse_rate()
    
    def _parse_rate(self):
        """Parse rate string into num_requests and duration"""
        num, period = self.rate.split('/')
        self.num_requests = int(num)
        
        durations = {
            'second': 1,
            'minute': 60,
            'hour': 3600,
            'day': 86400
        }
        self.duration = durations.get(period, 60)
    
    def _default_key_func(self, request):
        """Default key function using user or IP"""
        if request.user.is_authenticated:
            return f'throttle:user:{request.user.id}'
        return f'throttle:ip:{self._get_client_ip(request)}'
    
    def _get_client_ip(self, request):
        """Get client IP from request"""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def __call__(self, view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            # Get throttle key
            key = self.key_func(request)
            
            # Get current count
            current = cache.get(key, 0)
            
            if current >= self.num_requests:
                return JsonResponse({
                    'error': 'Rate limit exceeded. Please try again later.',
                    'retry_after': self.duration
                }, status=429)
            
            # Increment counter
            if current == 0:
                cache.set(key, 1, self.duration)
            else:
                cache.incr(key)
            
            return view_func(request, *args, **kwargs)
        
        return wrapper


# ============================================================================
# Batch Request Handler
# ============================================================================
class BatchRequestHandler:
    """
    Handle multiple requests in a single API call to reduce network overhead
    """
    
    @staticmethod
    def process_batch(requests_data):
        """
        Process multiple requests in batch
        
        Args:
            requests_data: List of dicts with 'method', 'endpoint', 'data'
        
        Returns:
            List of responses
        """
        responses = []
        for req_data in requests_data:
            try:
                # Process individual request
                # This is a simplified example - implement actual logic
                response = {
                    'success': True,
                    'endpoint': req_data.get('endpoint'),
                    'data': {}
                }
                responses.append(response)
            except Exception as e:
                responses.append({
                    'success': False,
                    'endpoint': req_data.get('endpoint'),
                    'error': str(e)
                })
        
        return responses


# ============================================================================
# Response Compression
# ============================================================================
def compress_json_response(data, threshold=1024):
    """
    Compress large JSON responses for faster transmission
    
    Args:
        data: Dictionary to return as JSON
        threshold: Minimum size in bytes before compression
    """
    import json
    import gzip
    
    json_str = json.dumps(data)
    
    if len(json_str) < threshold:
        return JsonResponse(data)
    
    # Compress the data
    compressed = gzip.compress(json_str.encode('utf-8'))
    
    response = JsonResponse(data)
    response['Content-Encoding'] = 'gzip'
    response.content = compressed
    
    return response


# ============================================================================
# Smart Pagination
# ============================================================================
class SmartPaginator:
    """
    Enhanced paginator that optimizes query execution
    """
    
    def __init__(self, queryset, per_page=25, optimize=True):
        from django.core.paginator import Paginator
        self.queryset = queryset
        self.per_page = per_page
        self.optimize = optimize
        
        if optimize:
            # Use count from cache if available
            cache_key = f'paginator_count:{queryset.model.__name__}'
            count = cache.get(cache_key)
            if count is None:
                count = queryset.count()
                cache.set(cache_key, count, timeout=60)  # Cache for 1 minute
        
        self.paginator = Paginator(queryset, per_page)
    
    def get_page(self, page_number):
        """Get a specific page"""
        return self.paginator.get_page(page_number)
    
    @staticmethod
    def invalidate_count_cache(model_class):
        """Invalidate count cache when data changes"""
        cache_key = f'paginator_count:{model_class.__name__}'
        cache.delete(cache_key)
