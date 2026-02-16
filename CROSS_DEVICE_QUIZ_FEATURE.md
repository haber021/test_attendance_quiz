# Cross-Device Quiz Continuity Feature

## Overview
This feature allows students to **continue their quiz from any device**. If a student starts a quiz on their laptop and the battery dies or they close the browser, they can open the quiz on their mobile phone and **continue exactly where they left off** - same questions, same answers, same score, same timer.

## ✅ How It Works

### Student Experience

**Scenario 1: Laptop Battery Dies**
1. Student starts quiz on laptop
2. Answers 5 out of 20 questions
3. Laptop battery dies or browser closes
4. Student opens phone
5. Logs in and starts the same quiz
6. **Quiz automatically resumes from question 6 with all previous answers saved!**

**Scenario 2: Switch Devices Mid-Quiz**
1. Student starts quiz on mobile during class
2. Gets home and wants to use laptop
3. Opens quiz on laptop
4. **Continues from exact same question with same progress!**

### Key Features
- ✅ **Device-Independent** - Works across laptop, mobile, tablet, any device
- ✅ **Auto-Save** - Saves progress automatically after each answer
- ✅ **Session Recovery** - Resumes from exact question and score
- ✅ **Timer Continuity** - Timer continues across devices
- ✅ **Answer Preservation** - All previous answers are saved
- ✅ **24-Hour Expiry** - Quiz state is kept for 24 hours

## 📊 Database Model

### CrossDeviceQuizState
Stores quiz state independently of browser sessions:

| Field | Description |
|-------|-------------|
| student | The student taking the quiz |
| subject | Subject being quizzed |
| folder | Question folder (optional) |
| state_key | Unique identifier (not tied to browser) |
| current_question_index | Which question student is on |
| question_bank | All questions in quiz |
| used_question_ids | Questions already shown |
| answers_data | Student's answers |
| current_score | Current score |
| correct_count | Correct answers count |
| wrong_count | Wrong answers count |
| time_remaining_seconds | Timer state |
| last_device_info | Last device used |
| last_ip_address | Last IP address |
| is_completed | Quiz finished? |
| is_active | State still valid? |
| expires_at | When state expires |

## 🔌 API Endpoints

### 1. Save Quiz State
**POST** `/api/quiz/save-state/`

Saves current quiz state for cross-device access.

**Request:**
```json
{
  "subject_id": 1,
  "folder_id": 5,
  "state_key": "quiz_12345_student_67890",
  "current_question_index": 5,
  "question_bank": [...],
  "used_question_ids": [1, 3, 5, 7, 9],
  "answers_data": {
    "1": "A",
    "3": "B",
    "5": "C"
  },
  "current_score": 15,
  "correct_count": 3,
  "wrong_count": 2,
  "time_remaining_seconds": 300
}
```

**Response:**
```json
{
  "success": true,
  "message": "Quiz state saved successfully (from 192.168.1.100)",
  "state_key": "quiz_12345_student_67890",
  "action": "updated",
  "progress": 25
}
```

### 2. Load Quiz State
**GET/POST** `/api/quiz/load-state/`

Retrieves saved quiz state to continue on another device.

**Request:**
```json
{
  "state_key": "quiz_12345_student_67890"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Quiz state loaded successfully",
  "state": {
    "state_key": "quiz_12345_student_67890",
    "current_question_index": 5,
    "question_bank": [...],
    "used_question_ids": [1, 3, 5, 7, 9],
    "answers_data": {...},
    "current_score": 15,
    "correct_count": 3,
    "wrong_count": 2,
    "time_remaining_seconds": 300,
    "is_completed": false,
    "progress": 25,
    "time_started": "2026-02-04T10:30:00Z",
    "last_updated": "2026-02-04T10:35:00Z"
  }
}
```

### 3. Complete Quiz
**POST** `/api/quiz/complete/`

Marks quiz as completed and deactivates the state.

**Request:**
```json
{
  "state_key": "quiz_12345_student_67890"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Quiz marked as completed"
}
```

## 💻 JavaScript Implementation Example

### Initialize Quiz with Cross-Device Support

```javascript
// Quiz State Manager
class CrossDeviceQuizManager {
    constructor(subjectId, folderId) {
        this.subjectId = subjectId;
        this.folderId = folderId;
        this.stateKey = `quiz_${subjectId}_${folderId}_student_${studentId}_${Date.now()}`;
        this.autoSaveInterval = null;
        this.state = {
            current_question_index: 0,
            question_bank: [],
            used_question_ids: [],
            answers_data: {},
            current_score: 0,
            correct_count: 0,
            wrong_count: 0,
            time_remaining_seconds: null
        };
    }
    
    // Try to load existing state on quiz start
    async initializeQuiz() {
        console.log('🔄 Checking for existing quiz state...');
        
        try {
            const response = await fetch('/api/quiz/load-state/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify({
                    state_key: this.stateKey,
                    subject_id: this.subjectId,
                    folder_id: this.folderId
                })
            });
            
            const data = await response.json();
            
            if (data.success && data.state) {
                // Resume from saved state
                console.log('✅ Found saved quiz state! Resuming...');
                this.state = data.state;
                this.restoreQuizState(data.state);
                this.showResumeMessage(data.state);
            } else {
                // Start fresh quiz
                console.log('🆕 Starting new quiz...');
                await this.startNewQuiz();
            }
            
            // Start auto-save
            this.startAutoSave();
            
        } catch (error) {
            console.error('Error loading quiz state:', error);
            await this.startNewQuiz();
        }
    }
    
    // Save current state to server
    async saveState() {
        try {
            const response = await fetch('/api/quiz/save-state/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify({
                    subject_id: this.subjectId,
                    folder_id: this.folderId,
                    state_key: this.stateKey,
                    ...this.state
                })
            });
            
            const data = await response.json();
            if (data.success) {
                console.log('💾 Quiz state saved (Progress: ' + data.progress + '%)');
            }
        } catch (error) {
            console.error('Error saving quiz state:', error);
        }
    }
    
    // Auto-save every 5 seconds
    startAutoSave() {
        this.autoSaveInterval = setInterval(() => {
            this.saveState();
        }, 5000); // Save every 5 seconds
    }
    
    stopAutoSave() {
        if (this.autoSaveInterval) {
            clearInterval(this.autoSaveInterval);
        }
    }
    
    // Update state when student answers
    recordAnswer(questionId, answer, isCorrect, points) {
        this.state.answers_data[questionId] = answer;
        this.state.used_question_ids.push(questionId);
        this.state.current_question_index++;
        
        if (isCorrect) {
            this.state.correct_count++;
            this.state.current_score += points;
        } else {
            this.state.wrong_count++;
        }
        
        // Save immediately after answer
        this.saveState();
    }
    
    // Update timer
    updateTimer(remainingSeconds) {
        this.state.time_remaining_seconds = remainingSeconds;
    }
    
    // Restore quiz state from saved data
    restoreQuizState(savedState) {
        // Set current question index
        currentQuestionIndex = savedState.current_question_index;
        
        // Restore score
        score = savedState.current_score;
        correctCount = savedState.correct_count;
        wrongCount = savedState.wrong_count;
        
        // Restore answers
        answersData = savedState.answers_data;
        
        // Restore timer if applicable
        if (savedState.time_remaining_seconds) {
            startTimer(savedState.time_remaining_seconds);
        }
        
        // Update UI
        updateScoreDisplay();
        updateProgressBar();
        loadQuestion(currentQuestionIndex);
    }
    
    // Show resume message to user
    showResumeMessage(savedState) {
        const lastUpdated = new Date(savedState.last_updated);
        const message = `
            📱 Resuming quiz from ${savedState.progress}% complete
            (Last updated: ${lastUpdated.toLocaleString()})
        `;
        showNotification(message, 'info');
    }
    
    // Mark quiz as complete
    async completeQuiz() {
        this.stopAutoSave();
        
        try {
            await fetch('/api/quiz/complete/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken')
                },
                body: JSON.stringify({
                    state_key: this.stateKey
                })
            });
        } catch (error) {
            console.error('Error completing quiz:', error);
        }
    }
}

// Usage in your quiz page
let quizManager;

async function initializeQuiz(subjectId, folderId) {
    quizManager = new CrossDeviceQuizManager(subjectId, folderId);
    await quizManager.initializeQuiz();
}

// When student answers a question
function handleAnswer(questionId, answer, isCorrect, points) {
    quizManager.recordAnswer(questionId, answer, isCorrect, points);
    // ... rest of your answer handling logic
}

// Update timer every second
setInterval(() => {
    if (timeRemaining > 0) {
        timeRemaining--;
        quizManager.updateTimer(timeRemaining);
    }
}, 1000);

// When quiz is finished
function finishQuiz() {
    quizManager.completeQuiz();
    // ... show results
}
```

## 🎯 Admin Panel Features

### Monitor Quiz States
**Admin Panel → Cross-Device Quiz States**

View all active quiz sessions:
- Student name and subject
- Progress (X/Y questions, percentage)
- Status (In Progress, Completed, Expired)
- Last device used (laptop 💻 or mobile 📱)
- Last IP address
- Time started and last updated

### Admin Actions
1. **Mark as completed** - Manually complete quiz states
2. **Deactivate states** - Invalidate quiz states
3. **Delete expired states** - Clean up old states

## 🔧 Configuration

### State Expiration
Quiz states expire after 24 hours by default. Expired states are automatically marked as inactive.

### State Key Generation
Generate unique state keys:
```javascript
const stateKey = `quiz_${subjectId}_${folderId}_student_${studentId}_${Date.now()}`;
```

Or use a simpler format:
```javascript
const stateKey = `${studentId}_${subjectId}_${folderId}`;
```

## 🧪 Testing

### Test Scenario 1: Resume on Same Device
1. Start quiz, answer 3 questions
2. Close browser tab
3. Reopen quiz
4. Should resume from question 4

### Test Scenario 2: Resume on Different Device
1. Start quiz on laptop, answer 5 questions
2. Open quiz on mobile
3. Should resume from question 6 with same score

### Test Scenario 3: Timer Continuity
1. Start timed quiz (10 minutes)
2. Answer questions for 3 minutes
3. Close and reopen
4. Timer should resume with 7 minutes remaining

## 📝 Best Practices

1. **Auto-Save Frequency**: Save every 5 seconds or after each answer
2. **State Key**: Use consistent key format across devices
3. **Error Handling**: Always handle network errors gracefully
4. **User Feedback**: Show resume message when loading saved state
5. **Cleanup**: Mark quiz as complete when finished

## 🔒 Security

- State keys are unique per student/quiz combination
- Only the student who created the state can access it
- States expire after 24 hours
- IP and device tracking for audit purposes

## 📱 Mobile Optimization

The cross-device feature is particularly useful for mobile users:
- No data loss if app is backgrounded
- Survive phone calls or notifications
- Continue on better device (laptop)
- Better battery management

## 🎓 Benefits

- **Student Convenience**: Continue quiz on any device
- **Reduce Frustration**: No lost progress from crashes/battery
- **Flexibility**: Choose best device for situation
- **Reliability**: Automatic state persistence
- **Audit Trail**: Track device usage and timing

---

**Status**: ✅ Feature implemented and ready to use!

**Migration**: 0062_crossdevicequizstate applied successfully
