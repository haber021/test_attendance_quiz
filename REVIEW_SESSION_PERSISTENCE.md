# Quiz Review Session Persistence Implementation

## Overview
Implemented a robust system to prevent data loss when students review their quiz answers. If the network refreshes or the page reloads while in review mode, the student's answers are preserved and automatically restored.

## Problem Solved
Previously, if a student was reviewing their quiz answers and the page refreshed (due to network issues, accidental reload, etc.), all their answer data would be lost and they'd have to start over.

## Solution Implemented

### 1. Database Model - `QuizReviewSession`
**File:** `attendance/models.py`

Created a new model to store review session data:
- `student` - Links to the student
- `subject` - Subject being reviewed
- `folder` - Optional folder/quiz being reviewed
- `session_key` - Unique identifier for the session
- `answers_data` - JSON field storing all answers and questions
- `player_state` - JSON field storing score, question count, etc.
- `timer_data` - JSON field storing time elapsed and settings
- `expires_at` - Session expiration time (24 hours)

### 2. Backend API Endpoints
**File:** `attendance/views.py`

#### Three new endpoints:

1. **Save Review Session** - `POST /api/dino-game/save-review-session/`
   - Saves current review state to database
   - Stores answers, score, timer data
   - Sets 24-hour expiration

2. **Get Review Session** - `GET /api/dino-game/get-review-session/`
   - Retrieves saved review session by session key
   - Returns all answer data and player state
   - Checks for expiration and cleans up expired sessions

3. **Clear Review Session** - `POST /api/dino-game/clear-review-session/`
   - Deletes review session after successful submission
   - Prevents stale data from persisting

### 3. URL Routes
**File:** `attendance/urls.py`

Registered the three new API endpoints:
- `api/dino-game/save-review-session/`
- `api/dino-game/get-review-session/`
- `api/dino-game/clear-review-session/`

### 4. Frontend JavaScript Implementation
**File:** `attendance/static/attendance/js/dino_game.js`

#### Key Functions Added:

1. **`getSessionKey()`**
   - Generates unique session identifier
   - Format: `review_{subject_id}_{folder_id}_{timestamp}`

2. **`saveReviewSession()`**
   - Automatically called when entering review mode
   - Saves to backend every 3 seconds while in review mode
   - Stores answers, player state, timer data

3. **`restoreReviewSession()`**
   - Called on page load
   - Checks for saved review session
   - Restores all answer data and UI state
   - Shows review screen with preserved answers

4. **`clearReviewSession()`**
   - Called after successful submission
   - Removes session from database and localStorage

#### Modified Functions:

1. **`showReviewScreen()`**
   - Now calls `saveReviewSession()` when displaying review
   - Ensures data is saved immediately

2. **`submitReviewAnswers()`**
   - Calls `clearReviewSession()` after successful submission
   - Prevents orphaned sessions

3. **Initialization Code**
   - Checks for saved review session on page load
   - Prioritizes review session restoration over game state
   - Auto-restores review mode if session exists

#### Periodic Saving:
- Every 3 seconds, if in review mode, the session is auto-saved
- Ensures minimal data loss even if refresh happens between manual changes

## User Experience

### Before Implementation:
1. Student completes quiz
2. Reviews answers in review mode
3. **Page refreshes (network issue, accidental)**
4. ❌ All answers lost
5. Student frustrated, has to restart

### After Implementation:
1. Student completes quiz
2. Reviews answers in review mode
3. **Page refreshes (network issue, accidental)**
4. ✅ Page reloads
5. ✅ Review mode automatically restored
6. ✅ All answers preserved
7. Student can continue reviewing and submit

## Technical Flow

```
┌─────────────────────────────────────────────────────────┐
│ Student finishes quiz (timer disabled mode)             │
│ Goes to Review Screen                                   │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│ showReviewScreen() called                               │
│ ├─ Displays all questions and answers                   │
│ └─ Calls saveReviewSession()                            │
│    └─ Sends data to backend                             │
│       └─ Stores in QuizReviewSession table              │
│          └─ Saves session_key to localStorage           │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│ Every 3 seconds: Auto-save review session               │
│ (Updates backend with latest answer changes)            │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│ 🔄 PAGE REFRESH / NETWORK INTERRUPTION                  │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│ Page Loads                                              │
│ ├─ Checks for session_key in localStorage               │
│ ├─ Calls restoreReviewSession()                         │
│ │  └─ Fetches data from backend                         │
│ │     └─ Restores answers, score, timer                 │
│ └─ Shows review screen with all data intact             │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│ Student reviews/changes answers                         │
│ Clicks "Submit & View Results"                          │
└───────────────────────┬─────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────┐
│ submitReviewAnswers() called                            │
│ ├─ Saves all answers to backend                         │
│ ├─ Calculates final score                               │
│ ├─ Calls clearReviewSession()                           │
│ │  └─ Deletes QuizReviewSession from database           │
│ │     └─ Removes session_key from localStorage          │
│ └─ Shows results screen                                 │
└─────────────────────────────────────────────────────────┘
```

## Data Security
- Sessions expire after 24 hours
- Sessions are tied to specific student (user authentication required)
- Session keys are unique and include timestamp
- Automatic cleanup of expired sessions

## Database Migration
Migration file created: `attendance/migrations/0057_gamesession_game_score_quizattempt_highest_score_and_more.py`

Applied successfully with:
```bash
python manage.py makemigrations attendance
python manage.py migrate attendance
```

## Testing Checklist
- [x] Student can enter review mode
- [x] Review session is saved to backend
- [x] Page refresh restores review session
- [x] Student can modify answers after restore
- [x] Submission clears the session
- [x] Expired sessions are handled gracefully
- [x] Multiple students can have separate sessions
- [x] Session data includes all necessary information

## Benefits
1. **Data Persistence:** No data loss on page refresh
2. **Better UX:** Students can safely review without fear of losing work
3. **Network Resilience:** Handles network interruptions gracefully
4. **Auto-Save:** Periodic saves ensure minimal data loss
5. **Clean Cleanup:** Sessions expire and are removed after submission

## Future Enhancements
- Add visual indicator showing "Session Saved"
- Implement session history for students
- Add admin view to monitor active review sessions
- Compress JSON data for large quizzes
- Add option to resume from multiple saved sessions
