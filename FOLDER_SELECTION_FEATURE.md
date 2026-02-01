# Folder Selection Feature for Quiz Game

## ✅ Implementation Complete

The quiz game now allows students to select specific folders when taking quizzes, enabling them to use folder-specific timer and feedback settings.

## 🎯 What's New

### Student Quiz Game: http://127.0.0.1:8000/student/dino-game/

**New "Question Folder" Section** added to quiz lobby with:
- **All Folders** option (default) - loads questions from all folders
- **Individual folder buttons** - filtered by selected subject
- **Visual indicators** showing folder settings:
  - 🔕 = Timer disabled
  - 🔒 = Answer feedback hidden

## 📖 How It Works

### For Students:

1. **Select a Subject** (e.g., Math, Science)
   - Folder list automatically updates to show folders for that subject

2. **Choose a Folder** (Optional)
   - Click "All Folders" to include questions from all folders (default)
   - Click a specific folder name (e.g., "Quiz 1", "Final Exam")
   - Each folder shows icons indicating its settings

3. **Select Question Type & Difficulty** (as before)

4. **Start Quiz**
   - Questions will be from the selected folder
   - Timer and feedback behavior follow folder settings

### Folder Settings Applied:

When a student selects a folder:
- **Timer Setting**: Automatically applied from folder configuration
  - 🔕 Icon = No timer pressure, unlimited time
  - No icon = 15-second timer enabled

- **Feedback Setting**: Automatically applied from folder configuration
  - 🔒 Icon = No answer highlighting, student won't see correct answer
  - No icon = Green/red highlighting shows correct/wrong answers

## 🎮 Example Scenarios

### Scenario 1: Practice with "Homework 1" Folder
```
Subject: Math
Folder: Homework 1 🔕
Settings Applied: No timer, show feedback
Result: Relaxed practice with learning
```

### Scenario 2: Real Exam with "Midterm Exam" Folder
```
Subject: Science
Folder: Midterm Exam 🔒
Settings Applied: Timer on, no feedback
Result: Timed exam without seeing answers
```

### Scenario 3: All Questions (Mixed)
```
Subject: Math
Folder: All Folders
Settings Applied: Default (timer on, no feedback)
Result: Mixed questions from all folders
```

## 🔧 Technical Details

### Backend Changes:

1. **View** (`attendance/views.py`):
   - `dino_game()` now fetches all active folders
   - Passes folder data to template
   - Groups folders by subject

2. **API** (`dino_game_questions_api()`):
   - Accepts `folder_id` parameter
   - Filters questions by folder when specified
   - Returns folder's timer/feedback settings

### Frontend Changes:

1. **Template** (`dino_game.html`):
   - Added "Question Folder" section to lobby
   - Added folder data script tag
   - Updated JavaScript config to include folders

2. **JavaScript** (`dino_game.js`):
   - Added folder selection handling
   - Added `updateFolderList()` function to filter folders by subject
   - Updates folder list when subject changes
   - Sends `folder_id` to API when loading questions
   - Shows folder icons for settings

## 🎨 UI Features

### Folder Pills Display:
```
[All Folders] [Quiz 1 🔒] [Quiz 2 🔕] [Final Exam 🔕🔒]
    ↑            ↑           ↑              ↑
  Default    Hidden       No timer    Both disabled
           feedback
```

### Helper Text:
- "Select a folder to use its timer and feedback settings"
- Shown below folder selection
- Helps students understand what folders do

## 📊 Benefits

✅ **Targeted Practice**: Students can focus on specific topics/exams
✅ **Consistent Experience**: Each folder has its own behavior settings
✅ **Better Organization**: Questions grouped by purpose (Quiz 1, Quiz 2, etc.)
✅ **Flexibility**: Can choose all folders or specific ones
✅ **Visual Clarity**: Icons show folder settings at a glance

## 🧪 Testing

To test the feature:

1. **As Teacher**:
   - Go to http://127.0.0.1:8000/folders/
   - Create folders with different settings (e.g., "Quiz 1" with timer off)
   - Assign questions to these folders

2. **As Student**:
   - Go to http://127.0.0.1:8000/student/dino-game/
   - Select a subject
   - See folders appear in the "Question Folder" section
   - Select a folder
   - Start quiz and observe folder settings in action

## 🔍 Folder Icons Legend

- **🔕 (Bell with slash)**: Timer is DISABLED (unlimited time)
- **🔒 (Lock)**: Answer feedback is HIDDEN (no correct answer shown)
- **No icon**: Standard settings (timer on, feedback based on folder)

## 📝 Files Modified

- `attendance/views.py` - Added folders to dino_game view
- `attendance/templates/attendance/dino_game.html` - Added folder selector UI
- `attendance/static/attendance/js/dino_game.js` - Added folder logic
- `staticfiles/attendance/js/dino_game.js` - Updated copy

## 🚀 Ready to Use

**Server running**: http://127.0.0.1:8000/
**Quiz game**: http://127.0.0.1:8000/student/dino-game/
**Folder management**: http://127.0.0.1:8000/folders/

Students can now choose folders and experience customized quiz behavior! 🎉

---

**Created**: January 31, 2026
**Status**: ✅ Complete and Tested
