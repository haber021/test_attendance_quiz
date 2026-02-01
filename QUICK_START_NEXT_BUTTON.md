# Quick Guide: Enable Next Button for Exams

## What is this feature?

When an adviser **disables the timer** during an exam, students can now use a **"Next Question →" button** to manually move between questions instead of being auto-advanced.

## How to Enable

### Step 1: Go to Admin Panel
Login to Django Admin → **Question Folders**

### Step 2: Edit Your Folder
Select the folder (e.g., "Quiz 1", "Midterm Exam")

### Step 3: Configure Settings

For **manual navigation** (students control pace):
```
☐ Timer enabled          (uncheck this)
☑ Show answer feedback   (check this - students see if correct)
☑ Enable next button     (check this - shows Next button)
```

For **timed quiz** (automatic):
```
☑ Timer enabled          (check this)
☐ Show answer feedback   (uncheck this)
☐ Enable next button     (uncheck this)
```

### Step 4: Save
Click "Save" button

## Student Experience

### With Next Button Enabled:
1. Student sees question
2. Student answers (no time limit)
3. Answer feedback appears (shows if correct/incorrect)
4. **"Next Question →" button appears**
5. Student clicks button when ready
6. Next question loads

### Without Next Button (Timer Mode):
1. Student sees question with 15-second timer
2. Student must answer quickly
3. Automatically moves to next question
4. No feedback shown

## When to Use Each Mode

**Use Next Button (No Timer) for:**
- Practice quizzes
- Learning exercises
- Students who need more time
- When you want thoughtful answers
- Review sessions

**Use Timer Mode (No Button) for:**
- Formal exams
- Speed tests
- When time management is important
- High-stakes assessments

## Visual Example

```
┌─────────────────────────────────────┐
│  Question 3 of 10                   │
│                                     │
│  What is 2 + 2?                    │
│                                     │
│  [ ] A. 3                          │
│  [✓] B. 4  ← (student clicked)     │
│  [ ] C. 5                          │
│  [ ] D. 6                          │
│                                     │
│  ✓ Correct!                        │
│                                     │
│     ┌──────────────────┐           │
│     │ Next Question → │           │
│     └──────────────────┘           │
└─────────────────────────────────────┘
```

## Troubleshooting

**Q: Button doesn't show up**
- A: Make sure BOTH boxes are checked:
  - ☑ Enable next button
  - ☐ Timer enabled (UNchecked)

**Q: Questions still auto-advance**
- A: Timer might be enabled. Disable it.

**Q: Students see button but nothing happens**
- A: Clear browser cache or refresh page

## Technical Details

- **Database Field**: `QuestionFolder.enable_next_button`
- **Default Value**: `False` (disabled)
- **Migration**: `0059_questionfolder_enable_next_button`
- **API Field**: `enable_next_button` in question API response

## Summary

| Setting | Timer | Feedback | Next Button | Behavior |
|---------|-------|----------|-------------|----------|
| Practice Mode | ❌ Off | ✅ On | ✅ On | Manual, see answers |
| Exam Mode | ✅ On | ❌ Off | ❌ Off | Timed, auto-advance |
| Review Mode | ❌ Off | ✅ On | ✅ On | Manual, see answers |
| Speed Test | ✅ On | ❌ Off | ❌ Off | Fast-paced |

---

**Need help?** Check the full documentation: `NEXT_BUTTON_FEATURE.md`
