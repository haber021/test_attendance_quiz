# Request Optimization - Quick Reference

## 🚀 Quick Import

```python
from core.view_helpers import (
    optimized_view,           # Cache & monitor views
    throttled_view,           # Rate limit requests
    optimize_student_query,   # Optimize student queries
    optimize_attendance_query,# Optimize attendance queries
    optimize_subject_query,   # Optimize subject queries
    optimized_json_response,  # Compressed JSON response
    batch_create_records,     # Fast bulk create
    batch_update_records,     # Fast bulk update
    process_heavy_task_async, # Run tasks in background
    get_or_cache,            # Cache helper
)
```

## 📝 Common Patterns

### 1. Cache a View (GET requests)
```python
@optimized_view(cache_timeout=60)  # Cache 60 seconds
def my_view(request):
    # Your code
    return render(request, 'template.html', context)
```

### 2. Rate Limit an API
```python
@throttled_view(rate='100/minute')  # Max 100/min
def api_endpoint(request):
    # Your code
    return JsonResponse(data)
```

### 3. Optimize Database Query
```python
# Before
students = Student.objects.all()

# After (faster)
students = optimize_student_query(Student.objects.all())
```

### 4. Compressed JSON Response
```python
# Before
return JsonResponse(large_data)

# After (smaller & faster)
return optimized_json_response(large_data, compress=True)
```

### 5. Bulk Create (100x faster)
```python
# Before (slow)
for data in items:
    Student.objects.create(**data)

# After (fast)
batch_create_records(Student, items, batch_size=100)
```

### 6. Async Heavy Task
```python
# Before (blocks request)
send_100_emails()  # Takes 30 seconds
return JsonResponse({'done': True})

# After (returns immediately)
task = process_heavy_task_async(send_100_emails)
return JsonResponse({'task_id': task['task_id']})
```

### 7. Cache Expensive Operation
```python
# Get or compute & cache
data = get_or_cache(
    'my_cache_key',
    lambda: expensive_database_query(),
    timeout=300  # 5 minutes
)
```

## 🎯 Rate Limit Options

```python
@throttled_view(rate='100/second')   # 100 per second
@throttled_view(rate='100/minute')   # 100 per minute
@throttled_view(rate='1000/hour')    # 1000 per hour
@throttled_view(rate='10000/day')    # 10000 per day
```

## 🔧 Query Optimizations

### Student Query
```python
students = optimize_student_query(
    Student.objects.filter(is_active=True)
)
# Automatically adds:
# - select_related('course', 'section', 'adviser')
# - prefetch_related('studentsubject_set', 'attendance_set')
```

### Attendance Query
```python
attendance = optimize_attendance_query(
    Attendance.objects.filter(date=today)
)
# Automatically adds:
# - select_related('student', 'subject', 'student__course')
```

### Subject Query
```python
subjects = optimize_subject_query(
    Subject.objects.all()
)
# Automatically adds:
# - select_related('course', 'instructor', 'adviser')
# - prefetch_related('subjectschedule_set')
```

## 💾 Cache Management

### Get or Cache
```python
from core.view_helpers import get_or_cache

# Cache function result
result = get_or_cache(
    cache_key='my_data',
    get_func=lambda: MyModel.objects.all(),
    timeout=300
)
```

### Invalidate Cache
```python
from core.view_helpers import invalidate_cache_pattern

# Invalidate specific patterns
invalidate_cache_pattern('student:*')
invalidate_cache_pattern('attendance:*')
```

### Cached Count
```python
from core.view_helpers import count_with_cache

# Cached count (faster)
total = count_with_cache(
    Student.objects.filter(is_active=True),
    cache_key='active_students_count',
    timeout=60
)
```

## ⚡ Batch Operations

### Batch Create
```python
from core.view_helpers import batch_create_records

students_data = [
    {'student_id': '001', 'name': 'John'},
    {'student_id': '002', 'name': 'Jane'},
    # ... 1000 more
]

created = batch_create_records(
    Student,           # Model class
    students_data,     # List of dicts
    batch_size=100     # Batch size
)
```

### Batch Update
```python
from core.view_helpers import batch_update_records

# Modify instances
for student in students:
    student.is_active = True

# Update in batches
batch_update_records(
    students,              # List of instances
    fields=['is_active'],  # Fields to update
    batch_size=100        # Batch size
)
```

## 🔄 Async Tasks

### Start Async Task
```python
from core.view_helpers import process_heavy_task_async

def heavy_task(param1, param2):
    # Your heavy processing
    return result

# Run asynchronously
task = process_heavy_task_async(heavy_task, 'value1', 'value2')
# Returns: {'task_id': 'uuid-here', 'status': 'queued'}
```

### Check Task Status
```python
from core.view_helpers import check_async_task_status

status = check_async_task_status(task_id)
# Returns: {'status': 'pending'} or
#          {'status': 'completed', 'result': {...}}
```

## 📊 Performance Monitoring

### Automatic (via Middleware)
All requests automatically logged with:
- Request duration
- Query count (DEBUG mode)
- Slow request warnings (>1 second)

### Check Response Headers
```
X-Request-Time: 0.045s
```

### View Logs
```bash
# Slow requests logged as warnings
tail -f logs/django.log | grep "Slow request"
```

## ⚙️ Settings (core/settings.py)

```python
# Request optimization settings
SLOW_REQUEST_THRESHOLD = 1.0  # Log if > 1 second
REQUEST_QUEUE_WORKERS = 3     # Background workers
ENABLE_QUERY_OPTIMIZATION = True

# Cache configuration
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'TIMEOUT': 300,  # 5 minutes default
    }
}
```

## 🎨 Complete Example

```python
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from core.view_helpers import (
    optimized_view,
    optimize_student_query,
    get_or_cache,
)
from attendance.models import Student

@login_required
@optimized_view(cache_timeout=60)
def student_dashboard(request):
    # Optimized query
    students = optimize_student_query(
        Student.objects.filter(is_active=True)
    )
    
    # Cached statistics
    stats = get_or_cache(
        'student_stats',
        lambda: {
            'total': students.count(),
            'present': students.filter(
                attendance__status='Present'
            ).count(),
        },
        timeout=60
    )
    
    return render(request, 'dashboard.html', {
        'students': students,
        'stats': stats
    })
```

## 🆘 Common Issues

### Cache Not Working?
```python
# Check settings.py has CACHES configured
# Verify cache backend is installed
# Clear cache: python manage.py clear_cache
```

### Throttling Too Strict?
```python
# Increase rate limit
@throttled_view(rate='1000/minute')  # More lenient

# Or remove for specific view
# (remove @throttled_view decorator)
```

### Queries Still Slow?
```python
# Add .only() or .defer() for large models
students = optimize_student_query(
    Student.objects.only('id', 'name', 'email')
)

# Use .iterator() for very large datasets
for student in students.iterator(chunk_size=100):
    process(student)
```

## 📚 More Help

- Full Guide: `REQUEST_OPTIMIZATION_GUIDE.md`
- Examples: `OPTIMIZATION_EXAMPLES.py`
- Core Code: `core/request_optimization.py`
- Helpers: `core/view_helpers.py`

## ✅ Quick Checklist

- [ ] Import helpers in your views
- [ ] Add `@optimized_view` to list views
- [ ] Add `@throttled_view` to API endpoints
- [ ] Use `optimize_*_query()` for database queries
- [ ] Replace `JsonResponse` with `optimized_json_response`
- [ ] Use batch operations for bulk inserts
- [ ] Move heavy tasks to async processing
- [ ] Monitor performance with logs
- [ ] Test with real traffic

---

**Remember:** Start small! Add one optimization at a time and measure the improvement.
