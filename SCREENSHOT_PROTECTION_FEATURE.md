# Screenshot Protection Feature

## Overview
This feature implements comprehensive screenshot protection during quiz answering and review sessions to prevent the spreading of exam questions.

## Implementation Date
February 1, 2026

## Components Modified

### 1. Backend - Views (attendance/views.py)
**New Endpoint:** `dino_game_screenshot_protection`
- **URL:** `/api/dino-game/screenshot-protection/`
- **Method:** POST
- **Authentication:** Required (login_required)
- **Purpose:** Verify screenshot protection is active during quiz/review sessions

#### Endpoint Details
```python
@login_required
@require_http_methods(["POST"])
def dino_game_screenshot_protection(request):
```

**Request Payload:**
```json
{
    "session_key": "quiz_1738396800000_abc123",
    "mode": "quiz"  // or "review"
}
```

**Response (Success):**
```json
{
    "success": true,
    "protection_active": true,
    "mode": "quiz",
    "message": "Screenshot protection is active",
    "timestamp": "2026-02-01T10:30:00+08:00"
}
```

**Response (Error):**
```json
{
    "error": "Session expired or invalid",
    "protection_active": false
}
```

### 2. URL Configuration (attendance/urls.py)
Added new route:
```python
path('api/dino-game/screenshot-protection/', 
     views.dino_game_screenshot_protection, 
     name='dino_game_screenshot_protection'),
```

### 3. Frontend - Template (attendance/templates/attendance/dino_game.html)
Added JavaScript functions for screenshot protection:

#### New Functions:
- `startScreenshotProtection(sessionKey, mode)` - Initiates protection monitoring
- `stopScreenshotProtection()` - Stops protection monitoring

#### Features:
1. **Periodic Verification**: Calls the backend endpoint every 30 seconds
2. **Session Tracking**: Uses unique session keys for each quiz/review session
3. **Mode Support**: Separate tracking for 'quiz' and 'review' modes
4. **Auto-Stop**: Automatically stops when quiz becomes inactive

### 4. Frontend - Game Logic (attendance/static/attendance/js/dino_game.js)

#### Modified Functions:

**startGame():**
```javascript
// Generate session key for screenshot protection
const sessionKey = 'quiz_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);

// Start screenshot protection for quiz mode
if (typeof window.startScreenshotProtection === 'function') {
    window.startScreenshotProtection(sessionKey, 'quiz');
}
```

**showReviewScreen():**
```javascript
// Generate session key for screenshot protection in review mode
const reviewSessionKey = 'review_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);

// Start screenshot protection for review mode
if (typeof window.startScreenshotProtection === 'function') {
    window.startScreenshotProtection(reviewSessionKey, 'review');
}
```

**submitReviewAnswers():**
```javascript
// Stop screenshot protection when submitting answers
if (typeof window.stopScreenshotProtection === 'function') {
    window.stopScreenshotProtection();
}
```

**endGame():**
```javascript
// Stop screenshot protection when game ends
if (timerEnabled) {
    if (typeof window.stopScreenshotProtection === 'function') {
        window.stopScreenshotProtection();
    }
}
```

## Existing Protection Measures

The template already includes these screenshot prevention mechanisms:

1. **Meta Tag Protection:**
   ```html
   <meta name="screenshot" content="disabled">
   ```

2. **CSS User Selection Prevention:**
   ```css
   body.quiz-active {
       -webkit-touch-callout: none;
       -webkit-user-select: none;
       user-select: none;
   }
   ```

3. **Keyboard Shortcut Prevention:**
   ```javascript
   // Prevents PrintScreen and Ctrl+Shift+S
   document.addEventListener('keydown', function(e) {
       if (e.key === 'PrintScreen' || 
           (e.ctrlKey && e.shiftKey && e.key === 'S')) {
           e.preventDefault();
           return false;
       }
   });
   ```

4. **Right-Click Prevention (Mobile):**
   ```javascript
   document.addEventListener('contextmenu', function(e) {
       if (quizActive && window.innerWidth <= 768) {
           e.preventDefault();
           return false;
       }
   });
   ```

5. **Text Selection Prevention (Mobile):**
   ```javascript
   document.addEventListener('selectstart', function(e) {
       if (quizActive && window.innerWidth <= 768) {
           e.preventDefault();
           return false;
       }
   });
   ```

## Security Features

### Session Validation
- Each quiz/review session has a unique session key
- Backend validates session existence before confirming protection
- Sessions are stored server-side for security

### Periodic Monitoring
- Protection status is checked every 30 seconds
- Immediate check on quiz/review start
- Automatic stop when session ends

### Mode Separation
- **Quiz Mode**: Active during question answering
- **Review Mode**: Active during answer review before submission
- Different session keys for each mode

### Logging
- All protection checks are logged server-side
- Includes student ID, session key, and mode
- Timestamps for audit trail

## How It Works

### Quiz Flow:
1. Student starts quiz → `startGame()` called
2. Unique session key generated (e.g., `quiz_1738396800000_abc123`)
3. `startScreenshotProtection()` initiated with session key and mode 'quiz'
4. Backend endpoint called immediately and every 30 seconds
5. Protection continues until quiz ends or review begins

### Review Flow:
1. Student enters review screen → `showReviewScreen()` called
2. New session key generated (e.g., `review_1738396850000_xyz789`)
3. `startScreenshotProtection()` initiated with new session key and mode 'review'
4. Protection continues until answers are submitted

### Completion:
1. Student submits answers → `submitReviewAnswers()` called
2. `stopScreenshotProtection()` stops the periodic checks
3. Protection ends

## API Testing

### Test the Endpoint:
```bash
# Using curl (with active session)
curl -X POST http://localhost:8000/api/dino-game/screenshot-protection/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=YOUR_SESSION_ID" \
  -H "X-CSRFToken: YOUR_CSRF_TOKEN" \
  -d '{
    "session_key": "quiz_1738396800000_test123",
    "mode": "quiz"
  }'
```

### Expected Response:
```json
{
  "success": true,
  "protection_active": true,
  "mode": "quiz",
  "message": "Screenshot protection is active",
  "timestamp": "2026-02-01T10:30:00+08:00"
}
```

## Browser Console Logs

When protection is active, you'll see:
```
Screenshot protection initialized: Screenshot protection is active
Screenshot protection active: Screenshot protection is active
Screenshot protection stopped
```

## Limitations

**Note:** While these measures make it difficult to take screenshots, they cannot completely prevent all screenshot methods:

1. **Physical Photos**: Cannot prevent photos of the screen with another device
2. **OS-Level Screenshots**: Some operating systems may bypass browser prevention
3. **Screen Recording Software**: External recording software may still work
4. **Browser Extensions**: Some extensions might bypass protections

## Recommendations

For maximum security, combine with:
1. **Proctoring Software**: Use third-party proctoring tools
2. **Browser Lockdown**: Require specific browsers with lockdown mode
3. **Physical Monitoring**: In-person or webcam proctoring
4. **Question Pools**: Use large question banks with randomization
5. **Time Limits**: Short time windows reduce opportunity for sharing
6. **Violation Tracking**: Already implemented tab-switch detection

## Monitoring and Analytics

The system logs:
- Each protection check attempt
- Student information
- Session keys
- Mode (quiz/review)
- Timestamps

**Log Location:** Django application logs
**Log Level:** INFO for successful checks, ERROR for failures

## Maintenance

### To disable protection:
Comment out the protection calls in `dino_game.js`:
```javascript
// if (typeof window.startScreenshotProtection === 'function') {
//     window.startScreenshotProtection(sessionKey, 'quiz');
// }
```

### To modify check interval:
Change the interval in `dino_game.html`:
```javascript
// Current: 30000 (30 seconds)
// Change to desired milliseconds
}, 30000);
```

### To add additional protection:
Add new checks in the `dino_game_screenshot_protection` endpoint in views.py

## Future Enhancements

Potential improvements:
1. **Screenshot Detection**: Detect when screenshots are taken (browser API limitation)
2. **Watermarking**: Add student-specific watermarks to questions
3. **Screen Blur**: Blur content when browser loses focus
4. **Activity Logging**: Log all user interactions during quiz
5. **AI Detection**: Detect unusual patterns that might indicate cheating

## Support

For issues or questions:
- Check Django logs for backend errors
- Check browser console for frontend errors
- Verify session is active when protection fails
- Ensure CSRF tokens are properly configured

---

**Last Updated:** February 1, 2026
**Version:** 1.0
**Status:** Active and Deployed
