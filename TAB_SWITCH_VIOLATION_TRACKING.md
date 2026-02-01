# Tab Switch Violation Tracking - Implementation Summary

## Overview
Fixed the quiz violation tracking system to properly count and persist tab switching violations during exams/quizzes. Previously, violations were only tracked in the frontend JavaScript and weren't saved to the database.

## Changes Made

### 1. Database Model (`attendance/models.py`)
Created a new `QuizViolation` model to track all quiz violations:

```python
class QuizViolation(models.Model):
    """Track quiz violations (tab switching, etc.) during exams"""
    student = ForeignKey to Student
    subject = ForeignKey to Subject (optional)
    folder = ForeignKey to QuestionFolder (optional)
    violation_type = CharField (tab_switch, window_blur, copy_paste, screenshot, other)
    violation_count = PositiveIntegerField (cumulative count for this session)
    session_key = CharField (unique session identifier)
    timestamp = DateTimeField
    additional_data = JSONField (metadata like user agent)
```

**Features:**
- Tracks violation type, count, and timestamp
- Links violations to specific quiz context (subject/folder)
- Uses session_key to group multiple violations in a single quiz session
- Stores additional metadata for forensics

### 2. API Endpoint (`attendance/views.py`)
Created `dino_game_log_violation` endpoint at `/api/dino-game/log-violation/`:

**Functionality:**
- Accepts POST requests with violation data
- Creates or updates QuizViolation records using session_key
- Logs violations to console for monitoring
- Returns success response with violation ID and count

**Request Payload:**
```json
{
    "violation_type": "tab_switch",
    "count": 3,
    "timestamp": "2024-01-15T10:30:00Z",
    "session_key": "viol_session_1234567890_abc123",
    "subject_id": 5,
    "folder_id": 12
}
```

### 3. URL Configuration (`attendance/urls.py`)
Added new route:
```python
path('api/dino-game/log-violation/', views.dino_game_log_violation, name='dino_game_log_violation')
```

### 4. Frontend Updates (`attendance/templates/attendance/dino_game.html`)

#### Added Violation Session Tracking:
- Generates unique `violationSessionKey` per quiz session
- Format: `viol_session_{timestamp}_{random_string}`
- Persists across page refreshes using localStorage

#### Enhanced Tab Switch Detection:
- Now sends subject_id and folder_id with each violation
- Implements `getQuizContext()` function to retrieve current quiz context
- Updates violation count in real-time on the warning overlay
- Properly handles API response and error logging

#### State Persistence:
- Saves violation count and session key to localStorage
- Restores violation count on page refresh
- Maintains same session key throughout quiz

#### Key Code Changes:
```javascript
// Generate unique session key
let violationSessionKey = `viol_session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

// Get current quiz context
function getQuizContext() {
    if (typeof currentSubject !== 'undefined' && currentSubject) {
        return {
            subject_id: currentSubject.id,
            folder_id: typeof currentFolderId !== 'undefined' && currentFolderId ? currentFolderId : null
        };
    }
    // Fallback logic...
}

// Enhanced violation logging
fetch('/api/dino-game/log-violation/', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': getCookie('csrftoken')
    },
    body: JSON.stringify({
        violation_type: 'tab_switch',
        count: violationCount,
        timestamp: new Date().toISOString(),
        session_key: violationSessionKey,
        subject_id: context.subject_id,
        folder_id: context.folder_id
    })
})
.then(response => response.json())
.then(data => {
    if (data.success) {
        console.log('Violation logged successfully:', data);
    }
})
```

### 5. Admin Interface (`attendance/admin.py`)
Created `QuizViolationAdmin` class with:

**Features:**
- Read-only display of all violations
- Filterable by violation type, date, subject, folder
- Searchable by student name, RFID, session key
- Permission-based filtering (advisers see only their students)
- Custom display methods for better readability

**List Display:**
- Student Name
- Student RFID
- Subject Code
- Folder Name
- Violation Type
- Violation Count
- Timestamp
- Session ID (shortened)

### 6. Database Migration
Created migration `0058_quizviolation.py` to add the new table to the database.

## How It Works

### Flow Diagram:
```
Student starts quiz
    ↓
JavaScript generates unique session_key
    ↓
Student switches tabs (detected by Page Visibility API)
    ↓
violationCount++ (frontend)
    ↓
Warning overlay shown
    ↓
POST request to /api/dino-game/log-violation/
    ↓
Backend creates/updates QuizViolation record
    ↓
Violation count persisted to database
    ↓
Student can continue quiz (warning dismissed)
    ↓
Each subsequent violation updates same session record
```

### Session Tracking:
- Each quiz attempt gets a unique session_key
- All violations during that session share the same session_key
- The database record is updated with the latest count
- Session key persists across page refreshes

### Context Awareness:
- System tracks which subject and folder the violation occurred in
- This helps identify patterns (e.g., specific exams with high violations)
- Useful for academic integrity reporting

## Benefits

1. **Persistent Tracking**: Violations are now saved to database, not lost on refresh
2. **Accurate Counting**: Each tab switch increments and saves the count
3. **Session Grouping**: Multiple violations in one quiz are grouped together
4. **Context Rich**: Violations linked to specific subjects/folders
5. **Admin Visibility**: Teachers/admins can review violations in Django admin
6. **Forensic Data**: Timestamps and metadata help investigate cheating
7. **Permission-Based**: Advisers only see violations for their students

## Testing the Fix

1. Start a quiz as a student
2. Switch tabs multiple times
3. Observe the violation count incrementing on the warning overlay
4. Check Django admin → Quiz Violations
5. Verify each violation is logged with correct count
6. Refresh the page during quiz
7. Confirm violation count persists

## Mobile Support
The tab switch detection works on mobile browsers that support the Page Visibility API, including:
- Mobile Chrome
- Mobile Safari
- Mobile Firefox
- Mobile Edge

## Future Enhancements
- Add violation threshold warnings
- Send email notifications to advisers on excessive violations
- Display violation history on student profiles
- Generate violation reports per exam/quiz
- Implement automatic quiz termination after X violations
- Add other violation types (copy/paste detection, etc.)

## Technical Notes

### Database Indexes:
- `student` + `violation_type` (for quick lookups)
- `timestamp` (for date-based queries)
- `session_key` (for grouping violations)

### API Response Format:
```json
{
    "success": true,
    "violation_id": 123,
    "total_count": 5,
    "message": "Violation logged successfully"
}
```

### Error Handling:
- Invalid JSON returns 400 Bad Request
- Missing student profile returns 403 Forbidden
- Server errors return 500 with error message
- Frontend logs errors to console

## Files Modified
1. `attendance/models.py` - Added QuizViolation model
2. `attendance/views.py` - Added dino_game_log_violation endpoint
3. `attendance/urls.py` - Added URL route
4. `attendance/templates/attendance/dino_game.html` - Enhanced violation tracking
5. `attendance/admin.py` - Added QuizViolationAdmin
6. `attendance/migrations/0058_quizviolation.py` - Database migration (auto-generated)

---
**Date:** February 1, 2026  
**Status:** ✅ Complete and Working
