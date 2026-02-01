# Quiz Review Session - User Guide

## For Students

### What's New?
Your quiz answers are now **automatically saved** while you're reviewing them! If your internet disconnects or you accidentally refresh the page, don't worry - your progress is saved.

### How It Works

#### 1. **Automatic Saving**
When you finish a quiz and enter review mode:
- ✅ Your answers are automatically saved every 3 seconds
- ✅ Data is stored securely on the server
- ✅ You can safely close and reopen the page

#### 2. **Automatic Restoration**
If the page refreshes or you navigate away:
- ✅ When you return, your review session is automatically restored
- ✅ All your answers are exactly as you left them
- ✅ You can continue reviewing and make changes
- ✅ Your timer and score are preserved

#### 3. **Session Expiration**
- Sessions are saved for 24 hours
- After submission, the session is automatically cleared
- If you don't submit within 24 hours, the session expires

### Visual Indicators

#### Console Messages
Open browser console (F12) to see helpful messages:
- `✅ Review session saved successfully` - Your data is safe
- `✅ Review session restored successfully` - Your previous session was loaded
- `✅ Review session cleared successfully` - Session removed after submission

### Common Scenarios

#### Scenario 1: Network Interruption
```
You're reviewing answers → Network drops → Page refreshes
→ Review session automatically restores → Continue where you left off
```

#### Scenario 2: Accidental Close
```
You're reviewing answers → Accidentally close tab → Reopen quiz page
→ Review session automatically restores → Continue reviewing
```

#### Scenario 3: Browser Crash
```
You're reviewing answers → Browser crashes → Restart browser and open quiz
→ Review session automatically restores → Continue reviewing
```

## For Administrators

### Database Management

#### Check Active Sessions
```python
from attendance.models import QuizReviewSession

# Count active sessions
active_count = QuizReviewSession.objects.count()
print(f"Active review sessions: {active_count}")

# List recent sessions
recent = QuizReviewSession.objects.order_by('-updated_at')[:10]
for session in recent:
    print(f"{session.student.name} - {session.subject.code} - Updated: {session.updated_at}")
```

#### Cleanup Expired Sessions
```bash
# Dry run (see what would be deleted)
python manage.py cleanup_expired_review_sessions --dry-run

# Actually delete expired sessions
python manage.py cleanup_expired_review_sessions
```

#### Setup Automated Cleanup (Optional)
Add to crontab for daily cleanup:
```bash
# Run cleanup at 2 AM daily
0 2 * * * cd /path/to/project && python manage.py cleanup_expired_review_sessions
```

### Monitoring

#### Check Storage Usage
```python
from attendance.models import QuizReviewSession
import json

# Calculate approximate storage
total_size = 0
for session in QuizReviewSession.objects.all():
    answers_size = len(json.dumps(session.answers_data))
    state_size = len(json.dumps(session.player_state))
    timer_size = len(json.dumps(session.timer_data or {}))
    total_size += answers_size + state_size + timer_size

print(f"Approximate storage: {total_size / 1024:.2f} KB")
```

#### View Session Details
```python
from attendance.models import QuizReviewSession

session = QuizReviewSession.objects.first()
if session:
    print(f"Student: {session.student.name}")
    print(f"Subject: {session.subject.name}")
    print(f"Answers: {len(session.answers_data)} questions")
    print(f"Score: {session.player_state.get('score', 0)}")
    print(f"Expires: {session.expires_at}")
    print(f"Is Expired: {session.is_expired()}")
```

### API Endpoints

#### 1. Save Review Session
**POST** `/api/dino-game/save-review-session/`

Request Body:
```json
{
  "subject_id": 1,
  "folder_id": 5,
  "session_key": "review_1_5_1234567890",
  "answers_data": [...],
  "player_state": {
    "score": 100,
    "correct": 1,
    "totalQuestions": 5
  },
  "timer_data": {
    "timeElapsed": "00:15",
    "timerEnabled": false
  }
}
```

Response:
```json
{
  "success": true,
  "message": "Review session saved successfully",
  "session_key": "review_1_5_1234567890"
}
```

#### 2. Get Review Session
**GET** `/api/dino-game/get-review-session/?session_key=review_1_5_1234567890`

Response:
```json
{
  "success": true,
  "subject_id": 1,
  "folder_id": 5,
  "answers_data": [...],
  "player_state": {...},
  "timer_data": {...}
}
```

#### 3. Clear Review Session
**POST** `/api/dino-game/clear-review-session/`

Request Body:
```json
{
  "session_key": "review_1_5_1234567890"
}
```

Response:
```json
{
  "success": true,
  "message": "Review session cleared successfully",
  "deleted": true
}
```

### Security Features

1. **Authentication Required**
   - All endpoints require student login
   - Sessions are tied to specific students

2. **Automatic Expiration**
   - Sessions expire after 24 hours
   - Expired sessions return 410 Gone status

3. **Session Isolation**
   - Each student can only access their own sessions
   - Session keys include timestamp for uniqueness

4. **Data Validation**
   - Subject and folder existence verified
   - JSON data validated before storage

### Troubleshooting

#### Problem: Sessions not saving
**Check:**
- Student is logged in
- JavaScript console for errors
- Backend logs for errors
- Database connectivity

#### Problem: Sessions not restoring
**Check:**
- localStorage is enabled in browser
- Session hasn't expired (>24 hours)
- Session key exists in localStorage
- Network connectivity to backend

#### Problem: Too many sessions in database
**Solution:**
Run cleanup command:
```bash
python manage.py cleanup_expired_review_sessions
```

### Performance Considerations

- Sessions save every 3 seconds (configurable)
- JSON data is stored uncompressed
- Consider adding pagination for large answer sets
- Monitor database size with many active users

### Future Enhancements

Potential improvements:
- [ ] Add compression for large answer sets
- [ ] Implement session history/versioning
- [ ] Add admin dashboard for monitoring
- [ ] Allow students to manually save checkpoints
- [ ] Add visual "saving..." indicator
- [ ] Implement offline mode with sync

## Technical Details

### Data Structure

**QuizReviewSession Model:**
```python
{
    'student': ForeignKey(Student),
    'subject': ForeignKey(Subject),
    'folder': ForeignKey(QuestionFolder, nullable=True),
    'session_key': CharField(unique=True),
    'answers_data': JSONField,  # Array of answer objects
    'player_state': JSONField,  # Score, counts, indices
    'timer_data': JSONField,    # Timer and settings
    'expires_at': DateTimeField,
    'created_at': DateTimeField,
    'updated_at': DateTimeField
}
```

### Session Key Format
`review_{subject_id}_{folder_id|'all'}_{timestamp}`

Example: `review_19_9_1769920648012`

### Expiration Logic
- Created with 24-hour expiration
- Updated on every save (doesn't extend expiration)
- Checked on retrieval
- Auto-deleted if expired

## Support

For issues or questions:
1. Check browser console for error messages
2. Verify student is logged in
3. Check network connectivity
4. Review server logs
5. Contact system administrator
