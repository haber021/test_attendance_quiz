# Testing Dinosaur Game Fix

## The Problem
The `window.DINO_GAME_CONFIG` was being set AFTER the game script loaded, causing `subjectCategories` to be an empty array.

## The Fix
1. Moved config script BEFORE the game.js file
2. Added extensive console logging to debug initialization
3. Added fallback re-initialization when clicking Start Game

## How to Test

### Step 1: Clear Browser Cache
**Important!** The browser might be caching the old JavaScript file.

**Option A - Hard Refresh:**
- Press `Ctrl + Shift + R` (Chrome/Edge)
- Or `Ctrl + F5`

**Option B - Clear Cache:**
- Press `F12` to open DevTools
- Right-click the refresh button
- Select "Empty Cache and Hard Reload"

### Step 2: Open the Game
1. Visit: http://127.0.0.1:8000/student/dino-game/
2. **Open Browser Console** (Press F12, then click "Console" tab)

### Step 3: Check Console Output
You should see logs like this:
```
DINO_GAME_CONFIG set: {studentName: "...", subjectCategories: Array(4), ...}
=== DINO GAME INITIALIZATION ===
Config: {studentName: "...", subjectCategories: Array(4), questionsApiUrl: "..."}
Subject categories loaded: Array(4) [...]
Subject count: 4
=== Initializing Current Subject ===
subjectListEl exists: true
Active pill found: true
Subject ID from pill: 1
✓ Initialized currentSubject: {id: 1, code: "CIS204A-25262", name: "...", semester: "..."}
=== Final currentSubject state: {id: 1, ...} ===
```

### Step 4: Test Subject Selection
1. Click on different subject pills (they should turn green)
2. Check console - should see: `=== Subject Pill Clicked ===`
3. Should see: `✓ Subject changed to: {id: X, name: "..."}`

### Step 5: Start the Game
1. Click "Start Game" button
2. Check console - should see:
```
=== Start Game Clicked ===
currentSubject before check: {id: X, ...}
✓ Starting game with subject: {id: X, ...}
Loading questions for: ... with params: subject_id=X&difficulty=easy
Loaded X questions for ...
```

## If It Still Doesn't Work

### Debug Checklist:
1. ❓ Is `Subject count:` showing 0?
   - The subject_categories isn't loading from the database
   - Check your Subject model has active subjects

2. ❓ Is `Active pill found:` showing false?
   - The HTML template isn't rendering subject pills
   - Check the template loop

3. ❓ Is `currentSubject before check:` showing null?
   - Subject initialization failed
   - Look at earlier logs for errors

4. ❓ Is `Loaded X questions` showing 0?
   - No questions in database for that subject/difficulty
   - Run: `python manage.py check_questions`
   - Run: `python manage.py add_sample_questions` (if needed)

### Force Reload Static Files
If changes aren't showing up:

**Option 1 - Disable Cache:**
```powershell
python manage.py runserver --insecure
```

**Option 2 - Collectstatic (if needed):**
```powershell
python manage.py collectstatic --noinput
```

**Option 3 - Add Version Parameter:**
In dino_game.html, change:
```html
<script src="{% static 'attendance/js/dino_game.js' %}?v=2"></script>
```

## Success Criteria
✅ No "Please select a subject first!" error when subject is selected  
✅ Console shows subject is properly initialized  
✅ Game starts and loads questions  
✅ Questions appear during gameplay  

## Still Having Issues?
Send screenshot of the browser console output from steps above.
