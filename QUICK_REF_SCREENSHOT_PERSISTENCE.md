# Quick Reference: Screenshot Count Persistence

## What Was Fixed

### Problem
- ❌ Screenshot count reset to 0 on page refresh
- ❌ Count stored only in JavaScript (not in database)
- ❌ Race conditions could cause lost counts

### Solution
- ✅ Screenshot count saved to database automatically
- ✅ Count persists across page refreshes
- ✅ Atomic increment prevents race conditions
- ✅ Instant UI feedback with server sync

## How It Works

### When Quiz Starts
```
1. Screenshot detection activates
2. System loads existing count from database
3. UI displays current count (even after refresh)
```

### When Screenshot Detected
```
1. UI updates immediately (optimistic)
2. Count saved to database (atomic)
3. UI syncs with actual database value
4. Warning overlay shows violation
```

### When Page Refreshed
```
1. Quiz state restored
2. Session key preserved
3. Count loaded from database
4. UI shows correct count ✅
```

## Key Features

### Database Persistence
- **Model**: `QuizViolation`
- **Type**: `violation_type='screenshot'`
- **Field**: `violation_count` (incremented atomically)
- **Key**: `session_key` (unique per quiz session)

### Atomic Operations
```python
# Backend uses F expression for safe increment
QuizViolation.objects.filter(id=violation.id).update(
    violation_count=F('violation_count') + 1
)
```

### Optimistic Updates
```javascript
// Frontend shows immediate feedback
const optimisticCount = screenshotCount + 1;
updateScreenshotCountUI(optimisticCount);
// Then syncs with database
```

## API Endpoints

### Log Screenshot
```
POST /api/dino-game/log-screenshot/
Body: {session_key, subject_id, folder_id, detection_method}
Response: {success, violation_count}
```

### Get Count
```
GET /api/dino-game/get-screenshot-count/?session_key=xxx
Response: {success, screenshot_count}
```

## Testing Quick Commands

### Check Database
```python
# Django shell
from attendance.models import QuizViolation

# Get all screenshot violations
QuizViolation.objects.filter(violation_type='screenshot')

# Get for specific session
QuizViolation.objects.get(session_key='viol_session_xxx')
```

### Test Scenarios

#### Test 1: Refresh Page
1. Start quiz
2. Take 3 screenshots
3. Refresh (F5)
4. **Expected**: Count still shows 3 ✅

#### Test 2: Multiple Screenshots
1. Start quiz
2. Rapidly take 5 screenshots
3. Check database
4. **Expected**: Count = 5 (all logged) ✅

## Files Changed

- `attendance/templates/attendance/dino_game.html`
  - Added `syncScreenshotCount()` function
  - Enhanced screenshot detection initialization
  - Optimistic UI updates

- `attendance/views.py`
  - Atomic increment with F expression
  - Row locking with `select_for_update()`

## Benefits

- ✅ No more count resets
- ✅ Accurate violation tracking
- ✅ Permanent audit trail
- ✅ Fair student assessment
- ✅ Teacher can review anytime

## Related Docs

- `SCREENSHOT_COUNT_PERSISTENCE_FIX.md` - Full documentation
- `SCREENSHOT_COUNT_FIX.md` - Tab switch vs screenshot fix
- `SCREENSHOT_DETECTION_COMPLETE.md` - Detection methods

---

**Status**: ✅ Production Ready  
**Last Updated**: February 1, 2026  
**No Database Migration Required**
