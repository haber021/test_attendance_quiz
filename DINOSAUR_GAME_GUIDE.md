# Dinosaur Run Game - Quick Fix Guide

## ✅ Issues Fixed

### 1. Subject Selection Not Working
**Problem:** Selecting a subject didn't initialize the game properly
**Solution:** 
- Fixed JSON encoding of subject categories in the template
- Added proper initialization function to read selected subject from active pill
- Added console logging for debugging

### 2. Game Wouldn't Start Without Questions
**Problem:** No questions in the database prevented game from starting
**Solution:**
- Added 21 sample questions to the database (5-6 per subject)
- Modified game to check for questions before starting
- Added helpful error message when no questions available
- Practice mode now uses fallback questions if database is empty

## 🎮 How to Use

### Playing the Game
1. Visit: http://127.0.0.1:8000/student/dino-game/
2. Select a subject (green pill = selected)
3. Choose difficulty: Easy, Medium, or Hard
4. Choose question type (optional): Multiple Choice, True/False, etc.
5. Click "Start Game" to begin

### Game Controls
- **Q, W, E, R keys** - Answer quiz questions (A, B, C, D)
- **Click** - Click answer buttons
- Answer correctly to boost speed (+10%)
- Wrong answers slow you down (-10%)

### Current Database Questions
- **CIS204A-25262**: 5 questions (Information System Innovations)
- **CIS204B-25262**: 5 questions (Information System Innovations)
- **CIS205A-25262**: 6 questions (Object Oriented Programming)
- **CIS205B-25262**: 5 questions (Object Oriented Programming)

## 📝 Adding Your Own Questions

### Method 1: Admin Panel (Recommended)
1. Visit: http://127.0.0.1:8000/admin/attendance/question/add/
2. Fill in the form:
   - **Subject**: Choose from dropdown
   - **Question Type**: Multiple Choice, True/False, etc.
   - **Difficulty**: Easy, Medium, Hard
   - **Question Text**: Your question
   - **Options A-D**: Answer choices
   - **Correct Answer**: A, B, C, or D
   - **Explanation**: Why the answer is correct (optional)
   - **Is Active**: Check this box
3. Click "Save"

### Method 2: Management Command
To add more generic sample questions:
```powershell
python manage.py add_sample_questions
```

To check how many questions you have:
```powershell
python manage.py check_questions
```

## 🔍 Troubleshooting

### "Please select a subject first!" Error
- **Cause**: Subject not properly selected
- **Fix**: Click on a subject pill to select it (should turn green)
- **Note**: This should be fixed now with the latest update

### "No questions found for [subject]" Error
- **Cause**: No questions in database for selected subject/difficulty
- **Fix**: 
  1. Add questions via admin panel
  2. Try different difficulty level
  3. Try "Practice Mode" (uses fallback questions)

### Game Starts But No Questions Appear
- **Cause**: Questions didn't load from API
- **Fix**: 
  1. Open browser console (F12) and check for errors
  2. Verify server is running
  3. Check if questions exist: `python manage.py check_questions`

### Browser Console Debugging
Press F12 to open developer tools, check Console tab for:
- "Loaded X questions for [subject]" - Confirms questions loaded
- "No subject selected" - Subject not initialized
- "Failed to load questions" - API error

## 🚀 Quick Test
1. Make sure server is running: `python manage.py runserver 127.0.0.1:8000`
2. Visit: http://127.0.0.1:8000/student/dino-game/
3. Select "Object Oriented Programming (CIS205A-25262)"
4. Choose "Easy" difficulty
5. Click "Start Game"
6. Game should start and show questions every 100 meters!

## 📊 Question Requirements
- Minimum 1 question needed to start game
- Recommended: 10+ questions per subject for variety
- Game randomly selects from available questions
- Questions repeat if you run out (game lasts 3 minutes max)

## 💡 Tips for Teachers
1. Create questions for each difficulty level
2. Mix different question types for variety
3. Add explanations to help students learn
4. Use "Is Active" checkbox to enable/disable questions
5. Questions are tied to subjects from your system
