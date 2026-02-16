# 🎨 Question Types Visual Guide

## Interface Overview

```
┌─────────────────────────────────────────────────────────────┐
│  Create Questions - Enhanced Interface                      │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Subject: CIS204B - Innovation & Technology Management      │
│  Folder: Quiz 1                                             │
│                                                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  Question 1                                                  │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  Enter your question here...                                │
│  ____________________________________________________________│
│                                                              │
│  ⭕ Multiple choice ▼     [ Easy ] [ Medium ] [ Hard ]     │
│                                                              │
│  ┌─ Type Dropdown ────────────────┐                        │
│  │ ⭕ Multiple choice              │                        │
│  │ ☑️  Checkboxes                  │  <- NEW!              │
│  │ 🔽 Dropdown                     │  <- NEW!              │
│  │ 📝 Short answer                 │  <- NEW!              │
│  │ 📄 Paragraph                    │  <- NEW!              │
│  │ ✓  True/False                   │                        │
│  │ 🧮 Calculation                  │                        │
│  └─────────────────────────────────┘                        │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Question Type Interfaces

### 1️⃣ Multiple Choice (Radio Buttons)

```
┌─────────────────────────────────────────────────────────────┐
│  What is the time complexity of binary search?              │
│  ____________________________________________________________│
│                                                              │
│  ⭕ Multiple choice ▼     [ Easy ] [ Medium ] [ Hard ]     │
│                                                              │
│  ⭕ Option 1: O(n)                                           │
│  ⭕ Option 2: O(log n)  ← Click to select as correct       │
│  ⭕ Option 3: O(n²)                                          │
│  ⭕ Option 4: O(1)                                           │
│                                                              │
│  + Add option                                               │
│                                                              │
│  💡 Explanation (Optional)                                  │
│  ____________________________________________________________│
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 2️⃣ Checkboxes (Multiple Selection) - NEW!

```
┌─────────────────────────────────────────────────────────────┐
│  Which of the following are programming languages?          │
│  ____________________________________________________________│
│                                                              │
│  ☑️  Checkboxes ▼         [ Easy ] [ Medium ] [ Hard ]     │
│                                                              │
│  ☑️ Option 1: Python      ← Checked (Correct)              │
│  ☐ Option 2: HTML         ← Unchecked (Incorrect)          │
│  ☑️ Option 3: Java        ← Checked (Correct)              │
│  ☑️ Option 4: JavaScript  ← Checked (Correct)              │
│                                                              │
│  + Add option                                               │
│                                                              │
│  💡 Students must select ALL correct answers to get credit  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 3️⃣ Dropdown (Compact Selection) - NEW!

```
┌─────────────────────────────────────────────────────────────┐
│  Select the correct data structure for LIFO operations:     │
│  ____________________________________________________________│
│                                                              │
│  🔽 Dropdown ▼            [ Easy ] [ Medium ] [ Hard ]     │
│                                                              │
│  ⭕ Option 1: Queue                                          │
│  ⭕ Option 2: Stack  ← Click to select as correct          │
│  ⭕ Option 3: Array                                          │
│  ⭕ Option 4: Linked List                                    │
│                                                              │
│  + Add option                                               │
│                                                              │
│  💡 Explanation: Stack follows Last-In-First-Out...         │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 4️⃣ Short Answer (Text Input) - NEW!

```
┌─────────────────────────────────────────────────────────────┐
│  What is the capital of France?                             │
│  ____________________________________________________________│
│                                                              │
│  📝 Short answer ▼        [ Easy ] [ Medium ] [ Hard ]     │
│                                                              │
│  ┌─ Expected Answer ─────────────────────────────────────┐ │
│  │                                                         │ │
│  │ Paris                                                   │ │
│  │                                                         │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
│  ☐ Case sensitive                                           │
│                                                              │
│  💡 Student answer will be checked against expected answer  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

### 5️⃣ Paragraph (Long Text) - NEW!

```
┌─────────────────────────────────────────────────────────────┐
│  Explain the difference between procedural and              │
│  object-oriented programming.                               │
│  ____________________________________________________________│
│                                                              │
│  📄 Paragraph ▼           [ Easy ] [ Medium ] [ Hard ]     │
│                                                              │
│  ┌─ Expected Answer ─────────────────────────────────────┐ │
│  │                                                         │ │
│  │ Procedural programming organizes code into             │ │
│  │ procedures or functions that operate on data,          │ │
│  │ while object-oriented programming structures           │ │
│  │ code around objects that combine data and              │ │
│  │ methods. OOP provides better code organization,        │ │
│  │ reusability, and encapsulation compared to             │ │
│  │ procedural approaches...                                │ │
│  │                                                         │ │
│  │                                                         │ │
│  └─────────────────────────────────────────────────────────┘ │
│                                                              │
│  ☐ Case sensitive                                           │
│                                                              │
│  💡 Provide model answer for grading reference              │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Type Selection Flow

```
User clicks question type dropdown
            │
            ├─── Selects "Multiple Choice" ──→ Shows options A-D + radio buttons
            │
            ├─── Selects "Checkboxes" ──────→ Shows options A-D + square checkboxes
            │                                  (Multiple selections allowed)
            │
            ├─── Selects "Dropdown" ────────→ Shows options A-D + radio buttons
            │                                  (Compact style)
            │
            ├─── Selects "Short Answer" ────→ Hides options
            │                                  Shows answer text field (small)
            │                                  Shows case-sensitive checkbox
            │
            └─── Selects "Paragraph" ───────→ Hides options
                                               Shows answer text field (large)
                                               Shows case-sensitive checkbox
```

---

## Interaction Patterns

### For Choice-Based Questions:

```
1. Type question text
   ↓
2. Select question type (Multiple Choice / Checkboxes / Dropdown)
   ↓
3. Fill option A
   ↓
4. Fill option B
   ↓
5. Add more options (C, D) if needed
   ↓
6. Mark correct answer(s):
   • Multiple Choice/Dropdown: Click ONE radio button
   • Checkboxes: Click MULTIPLE checkboxes
   ↓
7. Add explanation (optional)
   ↓
8. Save
```

### For Text-Based Questions:

```
1. Type question text
   ↓
2. Select question type (Short Answer / Paragraph)
   ↓
3. Options section automatically HIDES
   ↓
4. Answer text field automatically SHOWS
   ↓
5. Enter expected answer
   ↓
6. Toggle case-sensitive if needed
   ↓
7. Add explanation (optional)
   ↓
8. Save
```

---

## Visual Indicators

| Element | Appearance | Meaning |
|---------|------------|---------|
| ⭕ | Round, hollow | Radio button (single choice) |
| ⭕ (filled) | Round, filled blue | Selected radio button |
| ☐ | Square, hollow | Checkbox (multi-select) |
| ☑️ | Square, checked | Selected checkbox |
| 📝 | Text icon | Short answer input |
| 📄 | Document icon | Paragraph input |
| 🔽 | Dropdown icon | Dropdown selection |

---

## Button & Control Reference

```
[+] Add Question     - Creates a new blank question card
[📋] Copy           - Duplicates current question
[🗑️] Delete         - Removes current question
[💾] Save All       - Saves all questions at once

Difficulty Buttons:
[ Easy ]    - Green when selected
[ Medium ]  - Blue when selected (default)
[ Hard ]    - Red when selected

Additional Controls:
[💡] Toggle explanation field
[🖼️] Toggle image upload
[Required] Toggle switch - Enable/disable required flag
```

---

## Data Flow Diagram

```
User Interface
     │
     ├─── Multiple Choice ──→ option_a, option_b, option_c, option_d
     │                        correct_answer: "A"
     │
     ├─── Checkboxes ──────→ option_a, option_b, option_c, option_d
     │                        checkbox_answers: "A,C,D"
     │
     ├─── Dropdown ────────→ option_a, option_b, option_c, option_d
     │                        correct_answer: "B"
     │
     ├─── Short Answer ────→ answer_text: "Paris"
     │                        case_sensitive: false
     │
     └─── Paragraph ───────→ answer_text: "Detailed explanation..."
                              case_sensitive: false
          │
          ↓
     Database (Question Model)
          │
          ↓
     API / Views
          │
          ↓
     Student Quiz Interface
```

---

## Example Quiz Mix

A well-designed quiz might use all 5 types:

```
Quiz: Python Basics (10 Questions)

1. [Multiple Choice] What is Python?
2. [Short Answer] Who created Python?
3. [Checkboxes] Select all Python data types
4. [Dropdown] Match the operator to its function
5. [Paragraph] Explain list comprehension
6. [Multiple Choice] What does len() return?
7. [Checkboxes] Which are valid Python keywords?
8. [Short Answer] Extension for Python files?
9. [Dropdown] Choose the correct syntax
10. [Multiple Choice] What version is current?
```

---

## Mobile View

```
┌────────────────────────┐
│  📱 Question 1         │
├────────────────────────┤
│ Your question?         │
│ _____________________ │
│                        │
│ ⭕ Multiple choice ▼  │
│                        │
│ ⭕ Option 1           │
│ ⭕ Option 2           │
│                        │
│ [Easy] [Med] [Hard]   │
│                        │
│ [💾 Save]  [📋] [🗑️]  │
└────────────────────────┘
```

---

## Quick Tips

✅ **DO:**
- Mix question types for variety
- Use checkboxes for "select all" questions
- Use short answer for simple facts
- Use paragraph for detailed responses
- Add explanations to help learning

❌ **DON'T:**
- Use paragraph for simple yes/no
- Use checkboxes with only 1 correct answer
- Make short answers too complex
- Forget to mark correct answers
- Leave options blank

---

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| Tab | Move to next field |
| Enter | In question text = Add new line |
| Esc | Close dropdown menu |
| Ctrl+S | Save all questions |
| Delete | In empty field = Remove option |

---

## Success Messages

```
✅ "Successfully created 5 question(s)!"
✅ "Question type changed to Checkboxes"
✅ "Answer text saved"
✅ "Options validated successfully"
```

---

## Error Prevention

```
❌ Empty question text
   → Red border appears
   → Can't save until filled

❌ No correct answer selected
   → Warning message
   → Highlight answer section

❌ Text question without expected answer
   → Show error tooltip
   → Focus on answer field
```

---

For detailed technical documentation, see:
- [NEW_QUESTION_TYPES_FEATURE.md](NEW_QUESTION_TYPES_FEATURE.md)
- [QUICK_REF_QUESTION_TYPES.md](QUICK_REF_QUESTION_TYPES.md)
