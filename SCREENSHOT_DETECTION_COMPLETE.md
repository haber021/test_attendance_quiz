# Screenshot Detection and Counting System

## Overview
This system actively detects and counts screenshot attempts on mobile devices during quiz and review sessions, logging each attempt to the database and displaying a real-time counter to students.

**Implementation Date:** February 1, 2026  
**Status:** Active and Deployed

---

## How It Works

### Detection Methods

The system uses **6 different detection methods** to identify screenshot attempts:

#### 1. **Visibility API Detection** (iOS & Android)
- Monitors `visibilitychange` events
- Detects rapid visibility changes (100-3000ms)
- Quick hide/show pattern indicates screenshot
- **Reliability:** High on both platforms

#### 2. **Blur/Focus Detection** (Android)
- Tracks window `blur` and `focus` events
- Very short blur duration (50-500ms) indicates screenshot
- Common on Android devices
- **Reliability:** Medium-High on Android

#### 3. **Keyboard Gesture Detection** (Android)
- Detects Volume Down + Power button combination
- Monitors PrintScreen and Power key presses
- Prevents default screenshot behavior
- **Reliability:** High on Android

#### 4. **Touch Gesture Detection** (iOS)
- Monitors multi-touch events
- Detects 2+ simultaneous touches held for 100-300ms
- Pattern matches iOS screenshot gesture (Power + Home/Volume Up)
- **Reliability:** Medium on iOS

#### 5. **Orientation Change Detection**
- Monitors rapid orientation changes
- Some devices screenshot during rotate
- Detects change-and-revert patterns
- **Reliability:** Low (many false positives)

#### 6. **Clipboard Copy Detection**
- Monitors copy events without text selection
- Some screenshot tools copy to clipboard automatically
- **Reliability:** Medium

---

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    MOBILE DEVICE                        │
│                                                         │
│  Student Takes Screenshot                              │
│         ↓                                               │
│  Detection Method Triggered                            │
│         ↓                                               │
│  JavaScript Detection Function                         │
│         ↓                                               │
│  POST /api/dino-game/log-screenshot/                   │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│                  DJANGO BACKEND                         │
│                                                         │
│  dino_game_log_screenshot_attempt()                    │
│         ↓                                               │
│  Get/Create QuizViolation Record                       │
│         ↓                                               │
│  Increment screenshot_count                            │
│         ↓                                               │
│  Save to Database                                      │
│         ↓                                               │
│  Return Updated Count                                  │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│                  USER INTERFACE                         │
│                                                         │
│  Display Screenshot Counter                            │
│  Show Warning Message                                  │
│  Update Violation Display                              │
└─────────────────────────────────────────────────────────┘
```

---

## API Endpoints

### 1. Log Screenshot Attempt
**URL:** `/api/dino-game/log-screenshot/`  
**Method:** POST  
**Authentication:** Required

**Request:**
```json
{
  "session_key": "quiz_1738396800000_abc123",
  "subject_id": 5,
  "folder_id": 12,
  "detection_method": "visibility_api"
}
```

**Response (Success):**
```json
{
  "success": true,
  "violation_count": 3,
  "session_key": "quiz_1738396800000_abc123",
  "message": "Screenshot attempt logged"
}
```

**Detection Methods:**
- `visibility_api` - Visibility change detection
- `blur_focus` - Window blur/focus
- `keyboard_gesture` - Volume + Power keys
- `keyboard_shortcut` - PrintScreen key
- `touch_gesture` - Multi-touch pattern
- `orientation_change` - Screen rotation
- `clipboard_copy` - Clipboard activity

### 2. Get Screenshot Count
**URL:** `/api/dino-game/get-screenshot-count/`  
**Method:** GET  
**Authentication:** Required

**Request:**
```
GET /api/dino-game/get-screenshot-count/?session_key=quiz_1738396800000_abc123
```

**Response:**
```json
{
  "success": true,
  "screenshot_count": 3,
  "session_key": "quiz_1738396800000_abc123"
}
```

---

## Database Schema

### QuizViolation Model
```python
class QuizViolation(models.Model):
    student = ForeignKey(Student)
    subject = ForeignKey(Subject)
    folder = ForeignKey(QuestionFolder)
    violation_type = 'screenshot'  # Already exists in model
    violation_count = PositiveIntegerField()  # Increments on each attempt
    session_key = CharField(max_length=255)
    timestamp = DateTimeField(auto_now_add=True)
    additional_data = JSONField()  # Stores detection metadata
```

**Additional Data Structure:**
```json
{
  "detection_method": "visibility_api",
  "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0...)",
  "first_detected": "2026-02-01T10:30:00+08:00",
  "last_detected": "2026-02-01T10:35:00+08:00"
}
```

---

## User Interface

### Screenshot Counter Display
When a screenshot is detected, a warning appears in the top-right corner:

```
┌──────────────────────────────┐
│  📸  Screenshot Attempts     │
│      3                       │
└──────────────────────────────┘
```

**Styling:**
- Red gradient background (#ff4444 to #cc0000)
- White text, bold
- Animated entrance (slide from right)
- Pulse animation on update
- Fixed position, high z-index (10000)

---

## Integration Points

### JavaScript Functions

#### Start Detection
```javascript
window.startScreenshotDetection(sessionKey, subjectId, folderId)
```
- Called when quiz starts
- Called when review begins
- Activates all detection methods

#### Stop Detection
```javascript
window.stopScreenshotDetection()
```
- Called when quiz ends
- Called when answers submitted
- Deactivates all detection methods

#### Log Attempt
```javascript
logScreenshotAttempt(detectionMethod)
```
- Called by detection listeners
- Posts to backend API
- Updates UI counter

### Game Flow Integration

**Quiz Start → Start Detection**
```javascript
// In dino_game.js startGame()
if (typeof window.startScreenshotDetection === 'function') {
    window.startScreenshotDetection(sessionKey, currentSubject?.id, currentFolderId);
}
```

**Review Start → Continue Detection**
```javascript
// In dino_game.js showReviewScreen()
if (typeof window.startScreenshotDetection === 'function') {
    window.startScreenshotDetection(reviewSessionKey, currentSubject?.id, currentFolderId);
}
```

**Quiz End → Stop Detection**
```javascript
// In dino_game.js submitReviewAnswers() and endGame()
if (typeof window.stopScreenshotDetection === 'function') {
    window.stopScreenshotDetection();
}
```

---

## Testing

### Manual Testing on Mobile

#### iOS Testing:
1. Start a quiz on iPhone/iPad
2. Take screenshot: Press **Power + Volume Up** simultaneously
3. Check console: Should see "📸 Screenshot attempt detected"
4. Verify counter appears in top-right
5. Check database: QuizViolation record created

#### Android Testing:
1. Start a quiz on Android device
2. Take screenshot: Press **Power + Volume Down** simultaneously
3. Check console for detection message
4. Verify counter increments
5. Check database for violation record

### Browser Console Testing
```javascript
// Force trigger detection
window.startScreenshotDetection('test_session_123', 5, 12);

// Simulate visibility change
document.dispatchEvent(new Event('visibilitychange'));

// Check counter
console.log('Screenshot count:', screenshotCount);
```

### Database Testing
```python
# In Django shell
from attendance.models import QuizViolation, Student

student = Student.objects.first()
violations = QuizViolation.objects.filter(
    student=student,
    violation_type='screenshot'
)

for v in violations:
    print(f"{v.student.name}: {v.violation_count} attempts")
    print(f"  Method: {v.additional_data.get('detection_method')}")
    print(f"  Session: {v.session_key}")
```

---

## Monitoring and Reporting

### View Screenshot Violations

#### Django Admin
1. Navigate to Quiz Violations
2. Filter by violation_type = "screenshot"
3. View counts per student
4. Export to CSV if needed

#### Custom Query
```python
from django.db.models import Sum, Count
from attendance.models import QuizViolation

# Total screenshots per student
screenshot_stats = QuizViolation.objects.filter(
    violation_type='screenshot'
).values(
    'student__name',
    'student__student_number'
).annotate(
    total_attempts=Sum('violation_count'),
    sessions=Count('id')
).order_by('-total_attempts')
```

### Logs
All screenshot attempts are logged:
```
WARNING: Screenshot attempt detected - 
  Student: 2021-12345, 
  Session: quiz_1738396800000_abc123, 
  Count: 3, 
  Method: visibility_api
```

**Log Location:** Django application logs  
**Log Level:** WARNING

---

## Limitations

### Known Issues

1. **False Positives:**
   - Orientation change detection may trigger on normal rotations
   - Some legitimate app switching might be detected
   - Background notifications can cause visibility changes

2. **False Negatives:**
   - External screen capture apps may not be detected
   - Physical camera photos cannot be detected
   - Some screenshot methods bypass browser detection

3. **Platform Differences:**
   - iOS detection is harder than Android
   - Different devices have different screenshot methods
   - Browser limitations vary by platform

### Mitigation Strategies

1. **Use Multiple Detection Methods**
   - 6 different methods increase coverage
   - Cross-validation reduces false positives

2. **Log Detection Method**
   - Review which methods trigger most
   - Disable unreliable methods if needed
   - Analyze patterns for improvements

3. **Combine with Other Security**
   - Question pool rotation
   - Time limits
   - Tab switch detection
   - Randomization

---

## Configuration

### Enable/Disable Detection Methods

Edit `dino_game.html` to comment out specific methods:

```javascript
// Disable orientation detection (too many false positives)
/*
window.addEventListener('orientationchange', function() {
    // ... detection code ...
});
*/
```

### Adjust Sensitivity

```javascript
// Visibility detection - adjust time window
if (timeSinceLastChange > 1000 && timeSinceLastChange < 3000) {
    // Change to: > 500 && < 2000 for more sensitive
    // Change to: > 2000 && < 5000 for less sensitive
}

// Blur detection - adjust duration
if (blurDuration > 50 && blurDuration < 500) {
    // Change to: > 30 && < 300 for more sensitive
    // Change to: > 100 && < 1000 for less sensitive
}
```

### Display Settings

```javascript
// Update counter position
screenshotWarning.style.cssText = `
    position: fixed;
    top: 20px;        // Change position
    right: 20px;      // Change position
    // ... other styles
`;
```

---

## Best Practices

### For Instructors

1. **Monitor Regularly**
   - Check violation reports weekly
   - Look for patterns of abuse
   - Follow up with high-count students

2. **Set Clear Policies**
   - Inform students about detection
   - Define consequences for violations
   - Include in course syllabus

3. **Use as Deterrent**
   - Display counter prominently
   - Show students detection is active
   - Combine with warnings

### For Developers

1. **Test on Real Devices**
   - Desktop detection is limited
   - Mobile testing is essential
   - Test on iOS and Android

2. **Monitor Logs**
   - Check for errors
   - Review detection patterns
   - Adjust sensitivity as needed

3. **Update Detection Methods**
   - OS updates may change behavior
   - New screenshot methods emerge
   - Stay current with browser APIs

---

## Troubleshooting

### Counter Not Appearing
1. Check browser console for errors
2. Verify `startScreenshotDetection()` is called
3. Check if `quizActive` is true
4. Verify session key is set

### No Detection on Mobile
1. Test on real device (not simulator)
2. Check browser compatibility
3. Verify JavaScript is enabled
4. Check console logs

### Too Many False Positives
1. Review detection method in logs
2. Disable problematic methods
3. Adjust time windows/thresholds
4. Consider device-specific rules

### Database Not Updating
1. Check Django logs for errors
2. Verify student is authenticated
3. Check CSRF token
4. Test API endpoint directly

---

## Future Enhancements

### Potential Improvements

1. **AI-Based Detection**
   - Pattern recognition for screenshot behavior
   - Machine learning for anomaly detection
   - Behavioral analysis

2. **Proctoring Integration**
   - Combine with webcam monitoring
   - Screen recording analysis
   - Real-time alerts to instructors

3. **Advanced Analytics**
   - Heatmaps of violation times
   - Correlation with quiz difficulty
   - Student risk scoring

4. **Adaptive Thresholds**
   - Auto-adjust based on device
   - Learn from false positives
   - Personalized detection rules

5. **Instructor Dashboard**
   - Real-time monitoring
   - Live violation alerts
   - Detailed analytics

---

## Files Modified

```
attendance/views.py
  - Added: dino_game_log_screenshot_attempt()
  - Added: dino_game_get_screenshot_count()

attendance/urls.py
  - Added: /api/dino-game/log-screenshot/
  - Added: /api/dino-game/get-screenshot-count/

attendance/templates/attendance/dino_game.html
  - Added: Screenshot detection functions (6 methods)
  - Added: UI counter display
  - Added: Event listeners

attendance/static/attendance/js/dino_game.js
  - Modified: startGame() - start detection
  - Modified: showReviewScreen() - continue detection
  - Modified: submitReviewAnswers() - stop detection
  - Modified: endGame() - stop detection

attendance/models.py
  - Using existing QuizViolation model
  - violation_type='screenshot' already supported
```

---

## Support

### Documentation
- `SCREENSHOT_DETECTION_COMPLETE.md` - This document
- `SCREENSHOT_PROTECTION_FEATURE.md` - Prevention features
- `QUICK_REF_SCREENSHOT_PROTECTION.md` - Quick reference

### Testing
```bash
# Check violations in database
python manage.py shell
>>> from attendance.models import QuizViolation
>>> QuizViolation.objects.filter(violation_type='screenshot').count()
```

### Logs
```bash
# Check Django logs for screenshot attempts
tail -f logs/django.log | grep "Screenshot attempt"
```

---

**Version:** 1.0  
**Last Updated:** February 1, 2026  
**Status:** ✅ Active and Deployed

The screenshot detection system is now fully operational and integrated with the quiz system!
