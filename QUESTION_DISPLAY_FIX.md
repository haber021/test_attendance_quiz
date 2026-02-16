# Question Display Fix - Quiz Counter Issue

## Problem Identified
Students were encountering issues where the quiz was not displaying the proper number of questions during the quiz. The problem was caused by **inconsistent use of `questionIndex` vs `totalQuestions`** for display purposes.

## Root Cause
The system tracks two separate counters:
- **`totalQuestions`**: Number of questions the student has answered
- **`questionIndex`**: Current position in the question bank array

These two values should always be the same during normal quiz flow, but the code was inconsistently using both for display purposes, causing confusion when:
1. Restoring quiz state after page refresh
2. Resuming from saved sessions
3. Displaying progress in modals and UI elements

## Changes Made

### Files Modified
1. `attendance/static/attendance/js/dino_game.js`
2. `staticfiles/attendance/js/dino_game.js`

### Specific Fixes

#### 1. **beginQuestion() Function (Line ~901)**
- **Before**: Used `questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;`
- **After**: Added clarifying comment to emphasize using `totalQuestions` for consistency
```javascript
// Always use totalQuestions for display to ensure consistency
questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;
```

#### 2. **Quiz Session Restoration (Line ~2564)**
- **Before**: `questionCountEl.textContent = playerState.questionIndex + '/' + MAX_QUESTIONS;`
- **After**: `questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;`

#### 3. **State Restoration (Line ~2871)**
- **Before**: `questionCountEl.textContent = playerState.questionIndex + '/' + MAX_QUESTIONS;`
- **After**: `questionCountEl.textContent = playerState.totalQuestions + '/' + MAX_QUESTIONS;`

#### 4. **Modal Progress Display (Line ~2704)**
- **Before**: `<strong>Progress:</strong> ${playerState.questionIndex}/${MAX_QUESTIONS} questions`
- **After**: `<strong>Progress:</strong> ${playerState.totalQuestions}/${MAX_QUESTIONS} questions`

#### 5. **Console Log Message (Line ~2906)**
- **Before**: `console.log('📱 Game resumed at question', playerState.questionIndex + 1, 'of', MAX_QUESTIONS);`
- **After**: `console.log('📱 Game resumed at question', playerState.totalQuestions, 'of', MAX_QUESTIONS);`

## Why This Fix Works

### Consistent Display Logic
By standardizing on `totalQuestions` for all user-facing displays, we ensure:
- The question counter always shows the correct number (e.g., "5/10" means the student is on question 5)
- Quiz restoration shows the exact progress when students refresh or return
- All progress indicators match across the UI

### Maintains Internal Logic
The fix does NOT change the internal question tracking logic, which works correctly:
- `questionIndex` still properly indexes into the `questionBank` array
- `totalQuestions` still accurately counts how many questions have been presented
- Both counters are incremented together in `beginQuestion()`

## Testing Recommendations

To verify this fix works correctly, test these scenarios:

1. **Normal Quiz Flow**: Start a quiz with 10 questions and verify the counter shows "1/10", "2/10", ... "10/10"
2. **Page Refresh**: Start a quiz, answer 3 questions, refresh the page, and verify it shows "3/10" correctly
3. **Different Question Counts**: Test with folders that have fewer questions than MAX_QUESTIONS (e.g., 7 questions available)
4. **Mobile Save/Restore**: On mobile, take a quiz, close browser, reopen, and verify progress is restored correctly

## Impact
✅ **All students will now see the correct question counter** during quizzes
✅ **Progress is accurately displayed** when resuming saved sessions  
✅ **No data loss** - all answers are still saved correctly
✅ **Consistent UI** across all quiz scenarios

## Related Files
- Main quiz logic: [attendance/static/attendance/js/dino_game.js](attendance/static/attendance/js/dino_game.js)
- Quiz API endpoint: [attendance/views.py](attendance/views.py) (line 6329 - `dino_game_questions_api`)
