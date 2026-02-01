# Next Button Feature for Manual Question Navigation

## Overview
Added a "Next" button feature that allows students to manually navigate between questions during an exam when the timer is disabled. This gives advisers more control over the exam pace and allows students to proceed at their own speed.

## Feature Details

### When Active
The Next button appears when:
- **Timer is disabled** (`timer_enabled = False`)
- **Next button is enabled** (`enable_next_button = True`)

### Behavior
1. Student answers a question
2. Answer feedback is shown (if enabled)
3. A "Next Question →" button appears
4. Student clicks the button to proceed to the next question
5. Button disappears and next question loads

### Benefits
- ✅ Students can take their time without timer pressure
- ✅ Advisers have better control over exam flow
- ✅ Reduces anxiety for students who need more time
- ✅ Prevents automatic progression when reviewing answers
- ✅ Works perfectly with feedback enabled mode

## Configuration

### Database Field
**Model**: `QuestionFolder`
**Field**: `enable_next_button` (BooleanField, default=False)
**Help Text**: "Show Next button to manually navigate between questions (recommended when timer is disabled)"

### How to Enable

1. **Via Django Admin**:
   - Go to Admin → Question Folders
   - Select a folder
   - Check ✓ "Enable next button"
   - Optionally uncheck "Timer enabled"
   - Save

2. **Recommended Settings for Manual Navigation**:
   ```
   Timer Enabled: ❌ (disabled)
   Show Answer Feedback: ✅ (enabled - students see if they're correct)
   Enable Next Button: ✅ (enabled - manual progression)
   ```

3. **Recommended Settings for Timed Quiz**:
   ```
   Timer Enabled: ✅ (enabled - auto-progression)
   Show Answer Feedback: ❌ (disabled - no feedback)
   Enable Next Button: ❌ (disabled - timer handles progression)
   ```

## Technical Implementation

### Backend Changes
1. **Model** (`attendance/models.py`):
   - Added `enable_next_button` field to `QuestionFolder`

2. **API Response** (`attendance/views.py`):
   - `dino_game_questions_api` now includes `enable_next_button` in response
   - Folder data endpoints updated to include this setting

3. **Migration**: `0059_questionfolder_enable_next_button.py`

### Frontend Changes
1. **JavaScript** (`attendance/static/attendance/js/dino_game.js`):
   - New variable: `enableNextButton` to track setting
   - Function: `showNextButton()` - Creates and displays the button
   - Function: `hideNextButton()` - Hides the button
   - Function: `handleNextButtonClick()` - Handles button click
   - Modified `answerQuestion()` - Shows button instead of auto-advancing
   - Modified `beginQuestion()` - Hides button when new question starts

2. **CSS** (`attendance/static/attendance/js/dino_game.css`):
   - New class: `.quiz-next-button` with gradient styling
   - Hover and active states
   - Responsive design

## Usage Example

### Scenario: Untimed Practice Quiz
An adviser wants students to practice without time pressure:

1. Create a folder: "Practice Quiz 1"
2. Set:
   - Timer Enabled: **No** ❌
   - Show Answer Feedback: **Yes** ✅
   - Enable Next Button: **Yes** ✅
3. Students can:
   - See each question
   - Take their time to answer
   - See if they're correct
   - Click "Next" when ready

### Scenario: Timed Exam
An adviser wants a traditional timed exam:

1. Create a folder: "Midterm Exam"
2. Set:
   - Timer Enabled: **Yes** ✅ (15 seconds per question)
   - Show Answer Feedback: **No** ❌
   - Enable Next Button: **No** ❌
3. Students:
   - Must answer within time limit
   - Automatically move to next question
   - Don't see correct answers

## API Response Format

```json
{
  "questions": [...],
  "count": 10,
  "max_questions": 10,
  "timer_enabled": false,
  "show_answer_feedback": true,
  "enable_next_button": true
}
```

## User Interface

### Button Appearance
- **Color**: Blue gradient (#3b82f6 → #2563eb)
- **Text**: "Next Question →"
- **Position**: Centered below answer options
- **Size**: Minimum 200px wide
- **Animation**: Smooth hover and click effects

### Button States
- **Hidden**: During question display
- **Visible**: After student answers (when enabled)
- **Hover**: Slightly elevated with enhanced shadow
- **Active**: Pressed down effect

## Files Modified

1. `attendance/models.py` - Added field
2. `attendance/views.py` - Updated API responses
3. `attendance/static/attendance/js/dino_game.js` - Added button logic
4. `attendance/static/attendance/js/dino_game.css` - Added button styles
5. `attendance/migrations/0059_questionfolder_enable_next_button.py` - Database migration

## Testing

To test the feature:

1. Create a test folder with settings:
   - Timer: Disabled
   - Feedback: Enabled
   - Next Button: Enabled

2. Start a quiz from that folder

3. Answer a question

4. Verify:
   - ✓ Next button appears
   - ✓ No auto-progression occurs
   - ✓ Clicking button shows next question
   - ✓ Button hides for new question

## Troubleshooting

**Issue**: Next button doesn't appear
- Check: `enable_next_button = True` in folder settings
- Check: `timer_enabled = False` (button only works without timer)
- Check: Browser console for JavaScript errors

**Issue**: Questions auto-advance despite next button enabled
- Check: Timer might be enabled - disable it
- Check: JavaScript console for settings being loaded

**Issue**: Button appears but doesn't work
- Check: Browser console for click handler errors
- Clear browser cache and refresh

## Future Enhancements

Potential improvements:
- [ ] Add "Previous" button to review earlier questions
- [ ] Show progress indicator (Question 3 of 10)
- [ ] Add keyboard shortcut (e.g., Enter key)
- [ ] Customizable button text per folder
- [ ] Option to hide button after certain time

## Version
- **Feature Added**: February 2026
- **Migration**: 0059_questionfolder_enable_next_button
- **Status**: ✅ Production Ready
