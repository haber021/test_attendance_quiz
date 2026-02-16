# Cross-Device Quiz - Quick Start Guide

## What This Does

✅ **Student starts quiz on laptop → Battery dies → Continues on mobile from same question!**

## How It Works

### The Problem (Before)
- Student starts quiz on laptop
- Browser crashes or battery dies
- All progress is lost 😢
- Must start quiz over from beginning

### The Solution (Now)
- Student starts quiz on laptop
- System auto-saves progress every 5 seconds
- Student can continue on ANY device
- Progress, answers, score, and timer all preserved! 🎉

## Quick Implementation

### 1. Add to Your Quiz JavaScript

```javascript
// At the start of your quiz file
const stateKey = `quiz_${subjectId}_${folderId}_student_${studentId}`;

// Initialize quiz with cross-device support
async function startQuiz() {
    // Try to load existing state
    const response = await fetch('/api/quiz/load-state/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ state_key: stateKey })
    });
    
    const data = await response.json();
    
    if (data.success && data.state) {
        // Resume quiz
        console.log('Resuming quiz from ' + data.state.progress + '%');
        currentIndex = data.state.current_question_index;
        score = data.state.current_score;
        answers = data.state.answers_data;
        // ... restore other state
    } else {
        // Start new quiz
        console.log('Starting new quiz');
    }
}

// Auto-save progress every 5 seconds
setInterval(async () => {
    await fetch('/api/quiz/save-state/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            state_key: stateKey,
            subject_id: subjectId,
            folder_id: folderId,
            current_question_index: currentIndex,
            question_bank: questionBank,
            used_question_ids: usedIds,
            answers_data: answers,
            current_score: score,
            correct_count: correctCount,
            wrong_count: wrongCount,
            time_remaining_seconds: timeRemaining
        })
    });
}, 5000); // Save every 5 seconds

// When quiz is finished
async function finishQuiz() {
    await fetch('/api/quiz/complete/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ state_key: stateKey })
    });
}
```

## API Endpoints

### Save State
```
POST /api/quiz/save-state/
```
Saves current quiz progress

### Load State
```
GET/POST /api/quiz/load-state/?state_key=...
```
Loads saved quiz progress

### Complete Quiz
```
POST /api/quiz/complete/
```
Marks quiz as finished

## Test It

### Test 1: Browser Close
1. Start quiz, answer 3 questions
2. Close browser
3. Reopen browser, start same quiz
4. ✅ Should continue from question 4

### Test 2: Device Switch
1. Start quiz on laptop
2. Answer 5 questions
3. Open quiz on phone
4. ✅ Should continue from question 6

### Test 3: Timer
1. Start timed quiz (10 min)
2. Answer for 3 minutes
3. Close and reopen
4. ✅ Timer shows 7 minutes left

## Admin Monitoring

**Admin Panel → Cross-Device Quiz States**

See all active quizzes:
- Student name
- Progress (e.g., 5/20 questions)
- Last device (laptop 💻 or mobile 📱)
- Last updated time

## What Gets Saved

✅ Current question number  
✅ All answers given so far  
✅ Current score  
✅ Correct/wrong counts  
✅ Timer remaining  
✅ Question bank  
✅ Used question IDs  

## State Expiration

- Quiz states last **24 hours**
- After 24 hours, state is marked as expired
- Student must start fresh quiz

## Key Features

| Feature | Description |
|---------|-------------|
| 💾 Auto-Save | Every 5 seconds |
| 📱 Device-Independent | Works on any device |
| ⏱️ Timer Continuity | Timer continues across devices |
| 🔒 Student-Specific | Only student can access their state |
| 📊 Progress Tracking | See completion percentage |
| 🗓️ 24-Hour Expiry | States auto-expire |

## Files Modified

- ✅ `attendance/models.py` - Added CrossDeviceQuizState model
- ✅ `attendance/views.py` - Added 3 new API endpoints
- ✅ `attendance/urls.py` - Registered API routes
- ✅ `attendance/admin.py` - Added admin interface
- ✅ Migration: `0062_crossdevicequizstate.py` applied

## Status

✅ **Feature is ACTIVE and WORKING!**

Migration applied, database ready, APIs functional.

## Quick Commands

```bash
# Check migration status
python manage.py showmigrations attendance

# View quiz states in shell
python manage.py shell
>>> from attendance.models import CrossDeviceQuizState
>>> CrossDeviceQuizState.objects.all()

# Start server
python manage.py runserver
```

## Common Issues

### Issue: State not loading
**Solution**: Check state_key is consistent across devices

### Issue: State expired
**Solution**: States last 24 hours. After that, start new quiz.

### Issue: Progress not saving
**Solution**: Check browser console for errors. Verify CSRF token.

## Example State Key Formats

```javascript
// Option 1: Timestamp-based (unique every time)
`quiz_${subjectId}_${folderId}_student_${studentId}_${Date.now()}`

// Option 2: Reusable (one state per student/quiz)
`student_${studentId}_subject_${subjectId}_folder_${folderId}`

// Option 3: Session-based
`${sessionId}_quiz_${Date.now()}`
```

Choose based on your needs:
- **Option 1**: Separate state for each quiz attempt
- **Option 2**: One state that gets reused (recommended for cross-device)
- **Option 3**: Session-specific

## Summary

🎯 **Goal**: Let students continue quiz on any device

✅ **Implementation**: Auto-save progress, device-independent state

📱 **Usage**: Just login on another device and start the quiz

🔧 **Maintenance**: States auto-expire after 24 hours

---

**You're all set! Students can now switch devices mid-quiz! 🎉**
