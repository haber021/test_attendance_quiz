# Timer and Answer Feedback Control Feature

## Overview
This feature allows teachers/advisers to control the timer and answer feedback behavior for quiz questions through the Question Folders management interface.

## Features Implemented

### 1. Database Changes
- Added `timer_enabled` field to `QuestionFolder` model (default: True)
- Added `show_answer_feedback` field to `QuestionFolder` model (default: False)
- Migration created and applied: `0052_questionfolder_show_answer_feedback_and_more.py`

### 2. Folder Management UI Updates

#### Location: http://127.0.0.1:8000/folders/

#### New Table Columns:
- **Timer Column**: Shows ON/OFF badge indicating timer status
- **Feedback Column**: Shows SHOW/HIDE badge indicating answer feedback status

#### Create Folder Modal:
- ✅ **Enable Timer** checkbox (checked by default)
  - When enabled: Students must answer within 15 seconds time limit
  - When disabled: No timer shown, students can take as long as needed

- ✅ **Show Answer Feedback** checkbox (unchecked by default)
  - When enabled: Correct/incorrect answers are highlighted after selection
  - When disabled: No visual feedback, students move to next question without seeing correct answer

#### Edit Folder Modal:
- Same controls as Create Folder modal
- Can toggle timer and feedback settings for existing folders

### 3. Game Behavior Changes

#### Timer Control:
- If folder has `timer_enabled = True`:
  - 15-second countdown timer displayed
  - Progress bar shows remaining time
  - Question auto-advances on timeout
  
- If folder has `timer_enabled = False`:
  - Timer element hidden from UI
  - Progress bar removed
  - Students can take unlimited time to answer

#### Answer Feedback Control:
- If folder has `show_answer_feedback = True`:
  - Correct answer highlighted in GREEN
  - Incorrect answer highlighted in RED
  - 1200ms delay to show feedback before next question
  
- If folder has `show_answer_feedback = False`:
  - NO color highlighting shown
  - Buttons simply disabled
  - Quick 300ms transition to next question
  - **Students cannot see which answer was correct**

### 4. Technical Implementation

#### Backend Changes:
1. **Models** (`attendance/models.py`):
   ```python
   class QuestionFolder(models.Model):
       timer_enabled = models.BooleanField(default=True, help_text="Enable timer for questions in this folder")
       show_answer_feedback = models.BooleanField(default=False, help_text="Show correct/incorrect answer feedback immediately")
   ```

2. **Views** (`attendance/views.py`):
   - Updated `folder_create()` to handle new fields
   - Updated `folder_edit()` to handle new fields
   - Updated `dino_game_questions_api()` to return folder settings

3. **API Response** includes:
   ```json
   {
       "questions": [...],
       "timer_enabled": true,
       "show_answer_feedback": false
   }
   ```

#### Frontend Changes:
1. **Template** (`attendance/templates/attendance/folder_list.html`):
   - Added Timer and Feedback columns to table
   - Added checkboxes to Create/Edit modals
   - Added helpful tooltips

2. **JavaScript** (`attendance/static/attendance/js/dino_game.js`):
   - Captures `timerEnabled` and `showAnswerFeedback` from API
   - Conditionally shows/hides timer based on setting
   - Conditionally shows/hides answer feedback based on setting
   - Adjusts delay time between questions (1200ms vs 300ms)

## Usage Instructions

### For Teachers/Advisers:

1. **Navigate to Folder Management**
   - Go to http://127.0.0.1:8000/folders/
   - Or click "Manage Question Folders" from the Questions page

2. **Create New Folder with Settings**
   - Click "Create New Folder"
   - Select Subject
   - Enter folder name (e.g., "Quiz 1", "Final Exam")
   - Toggle settings:
     - ✅ **Enable Timer**: Check to enforce 15-second time limit
     - ✅ **Show Answer Feedback**: Check to show correct/incorrect answers
   - Click "Create Folder"

3. **Edit Existing Folder**
   - Click pencil icon on any folder row
   - Modify timer and feedback settings
   - Click "Save Changes"

4. **Assign Questions to Folders**
   - When creating/editing questions, select the appropriate folder
   - All questions in a folder inherit its timer/feedback settings

### For Students:

- Students experience different behaviors based on folder settings:
  - **With Timer**: Must answer quickly within 15 seconds
  - **Without Timer**: Can take their time to think
  - **With Feedback**: See green (correct) or red (incorrect) highlighting
  - **Without Feedback**: Move immediately to next question without knowing if they were right

## Common Use Cases

### 1. Timed Quiz (Strict Mode)
- Timer: **ON**
- Feedback: **OFF**
- Best for: Formal exams, assessments where students shouldn't see answers

### 2. Practice Mode (Learning)
- Timer: **OFF**
- Feedback: **ON**
- Best for: Study sessions, homework, self-paced learning

### 3. Speed Challenge
- Timer: **ON**
- Feedback: **ON**
- Best for: Competitive quizzes, quick reviews

### 4. Untimed Exam
- Timer: **OFF**
- Feedback: **OFF**
- Best for: Open-book tests, thoughtful assessments

## Testing

To test the feature:
1. Create a new folder with timer OFF and feedback OFF
2. Assign questions to that folder
3. Start the quiz game as a student
4. Observe:
   - No timer countdown appears
   - After answering, question immediately changes without showing correct answer
   - Students cannot "learn" the answers by seeing feedback

## Files Modified

- `attendance/models.py` - Added fields to QuestionFolder
- `attendance/migrations/0052_questionfolder_show_answer_feedback_and_more.py` - Migration
- `attendance/views.py` - Updated folder CRUD and API views
- `attendance/templates/attendance/folder_list.html` - Added UI controls
- `attendance/static/attendance/js/dino_game.js` - Added conditional logic
- `staticfiles/attendance/js/dino_game.js` - Copied updated JS

## Benefits

✅ **Flexibility**: Teachers can customize quiz behavior per folder
✅ **Security**: Can prevent students from seeing answers during real exams
✅ **Learning**: Can show feedback for practice sessions
✅ **Time Management**: Can enforce time limits or allow unlimited time
✅ **User-Friendly**: Simple checkboxes, no complex configuration

---

**Created**: January 31, 2026
**Status**: ✅ Complete and Ready for Use
