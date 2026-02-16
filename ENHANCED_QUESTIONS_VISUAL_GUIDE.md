# 📸 Visual Guide for Enhanced Question Creator

## What Users Will See

### Screen 1: Landing Page (Question Setup)
```
┌────────────────────────────────────────────────────────┐
│  📚 Question Setup                                      │
│                                                         │
│  Step 1: Select Subject                                │
│  ┌──────────────────────────────────┐                 │
│  │ CIS204B - Object Oriented Prog  ▼│                 │
│  └──────────────────────────────────┘                 │
│                                                         │
│  Step 2: Select Folder (Optional)                      │
│  ┌──────────────────────────────────┐                 │
│  │ Quiz 1                           ▼│                 │
│  └──────────────────────────────────┘                 │
│                                                         │
│           [Continue to Add Questions →]                │
└────────────────────────────────────────────────────────┘
```

### Screen 2: Enhanced Question Creator (Main Interface)
```
┌────────────────────────────────────────────────────────────────┐
│  Subject: CIS204B - OOP          Folder: Quiz 1                │
│  [← Change Subject]                                            │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│  Question                                                       │
│  What is encapsulation in Object-Oriented Programming?         │
│  ____________________________________________________________  │
│                                                                 │
│  ⊙ Multiple choice ▼           [Easy] [Medium] [Hard]         │
│                                                                 │
│  ○ A way to create objects      __________________ ✕           │
│  ⦿ Bundling data with methods   __________________ ✓           │
│  ○ Inheriting from parent class __________________ ✕           │
│  ○ Add option   or   add "Other"                               │
│                                                                 │
│  [💡] [🖼️] [📋] [🗑️]                    Required ⚪ ON        │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│                    [+ Add Question]                             │
└────────────────────────────────────────────────────────────────┘

                                     [Cancel] [Save All Questions]
```

### Screen 3: With Explanation Expanded
```
┌────────────────────────────────────────────────────────────────┐
│  Question                                                       │
│  What is the output of: print(2 ** 3)                          │
│  ____________________________________________________________  │
│                                                                 │
│  ⊙ Multiple choice ▼           [Easy] [Medium] [Hard]         │
│                                                                 │
│  ○ 6      __________________ ✕                                 │
│  ⦿ 8      __________________ ✓                                 │
│  ○ 9      __________________ ✕                                 │
│  ○ 23     __________________ ✕                                 │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐ │
│  │ 💡 Answer Explanation (Optional)                          │ │
│  │ _________________________________________________________ │ │
│  │ The ** operator represents exponentiation in Python.     │ │
│  │ So 2 ** 3 means 2 to the power of 3, which equals 8.    │ │
│  └──────────────────────────────────────────────────────────┘ │
│                                                                 │
│  [💡] [🖼️] [📋] [🗑️]                    Required ⚪ ON        │
└────────────────────────────────────────────────────────────────┘
```

### Screen 4: Multiple Questions
```
┌────────────────────────────────────────────────────────────────┐
│  Question #1                                                    │
│  What is a class in OOP?                                       │
│  ○ A   ○ B   ⦿ C   ○ D                    [💡] [🖼️] [📋] [🗑️] │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│  Question #2                                                    │
│  What is inheritance?                                          │
│  ⦿ A   ○ B   ○ C   ○ D                    [💡] [🖼️] [📋] [🗑️] │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│  Question #3                                                    │
│  Define polymorphism...                                        │
│  ○ A   ⦿ B   ○ C                          [💡] [🖼️] [📋] [🗑️] │
└────────────────────────────────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────┐
│                    [+ Add Question]                             │
└────────────────────────────────────────────────────────────────┘

                                     [Cancel] [Save All Questions]
```

### Screen 5: Success State
```
┌────────────────────────────────────────────────────────────────┐
│                                                                 │
│                    ✅ 5 questions saved!                       │
│                                                                 │
│              Redirecting to question list...                   │
│                                                                 │
└────────────────────────────────────────────────────────────────┘
```

## 🎨 Color Reference

```
Primary Actions:    #1a73e8  ████ (Blue)
Success/Correct:    #34a853  ████ (Green)
Warning/Delete:     #ea4335  ████ (Red)
Text/Icons:         #5f6368  ████ (Gray)
Background:         #f8f9fa  ████ (Light Gray)
Borders:            #dadce0  ████ (Border Gray)
```

## 🎯 Icon Legend

| Icon | Name | Meaning |
|------|------|---------|
| ⊙ | Radio Circle | Question type selector |
| ○ | Empty Radio | Not selected |
| ⦿ | Filled Radio | Correct answer ✓ |
| 💡 | Lightbulb | Add/view explanation |
| 🖼️ | Picture | Add image |
| 📋 | Clipboard | Duplicate question |
| 🗑️ | Trash | Delete question |
| ⚪ | Toggle | Required switch |
| ✕ | X | Close/remove |
| ✓ | Check | Correct/selected |

## 📱 Mobile View

```
┌─────────────────────────┐
│ CIS204B    Quiz 1       │
│ [← Change]              │
├─────────────────────────┤
│                         │
│ Question                │
│ What is...             │
│ _____________________  │
│                         │
│ ⊙ Multiple choice ▼    │
│                         │
│ [Easy][Med][Hard]      │
│                         │
│ ○ Option A ________    │
│ ⦿ Option B ________ ✓  │
│ ○ Option C ________    │
│                         │
│ [💡][🖼️][📋][🗑️]        │
│ Required ⚪ ON         │
│                         │
├─────────────────────────┤
│    [+ Add Question]     │
│                         │
│ [Cancel] [Save All]    │
└─────────────────────────┘
```

## 🖱️ Interaction States

### Hover States
```
Button Hover:      Light gray background (#f1f3f4)
Card Hover:        Elevated shadow
Icon Hover:        Color change to primary (#1a73e8)
Delete Hover:      Red color (#ea4335)
```

### Focus States
```
Input Focus:       Blue bottom border (#1a73e8)
Card Focus:        Left border turns blue
Dropdown Open:     White background with shadow
```

### Active States
```
Difficulty Active: Colored background (green/blue/red)
Radio Active:      Filled with checkmark
Toggle Active:     Blue background, slider right
```

## 🎬 Animation Examples

### Add Question Animation
```
Frame 1: [+ Add Question]  ← Click
         ↓
Frame 2: [Loading...]       ← Brief moment
         ↓
Frame 3: New card appears   ← Fade in from top
         [Question #4]
```

### Save Success Animation
```
Frame 1: [Save All]         ← Click
         ↓
Frame 2: [Saving...]        ← Button disabled
         ↓
Frame 3: ✅ Success!        ← Toast slides up
         ↓
Frame 4: Redirect           ← Navigate to list
```

### Delete Animation
```
Frame 1: Question Card      ← Click delete icon
         ↓
Frame 2: Card fades out     ← Opacity 0
         ↓
Frame 3: Card removed       ← Smooth collapse
         ↓
Frame 4: Cards reorder      ← Renumber remaining
```

## 📐 Layout Specifications

### Desktop (> 768px)
```
Container width:   770px max
Card padding:      2rem (32px)
Gap between cards: 1rem (16px)
Button height:     48px
Input height:      Auto (min 60px)
```

### Tablet (≤ 768px)
```
Container width:   100% - 2rem padding
Card padding:      1.5rem (24px)
Gap between cards: 0.75rem (12px)
Button height:     44px
```

### Mobile (≤ 480px)
```
Container width:   100% - 1rem padding
Card padding:      1rem (16px)
Gap between cards: 0.5rem (8px)
Button height:     40px (touch-friendly)
```

## 🎨 Typography Scale

```
Page Title:        32px (2rem)    - Bold
Card Title:        18px (1.125rem) - Medium
Question Text:     16px (1rem)    - Regular
Option Text:       15px (0.95rem) - Regular
Labels:            14px (0.9rem)  - Regular
Helper Text:       13px (0.8rem)  - Light
```

## ✨ Microinteractions

### Radio Button Click
```
1. Click radio button
2. Previous selection clears (○)
3. New selection fills (⦿)
4. Checkmark appears (✓)
5. Subtle scale animation (1.0 → 1.1 → 1.0)
Duration: 200ms
```

### Option Add
```
1. Click "Add option"
2. New option field appears below
3. Slide down animation
4. Auto-focus on new input
Duration: 300ms
```

### Card Duplicate
```
1. Click duplicate icon (📋)
2. Icon briefly scales up
3. New card appears below original
4. Slide in from top
5. Values copied automatically
Duration: 400ms
```

## 🎯 User Flow Diagram

```
Start
  │
  ├─→ Question Setup Page
  │     │
  │     ├─→ Select Subject (Required)
  │     ├─→ Select Folder (Optional)
  │     └─→ Click "Continue"
  │
  ├─→ Enhanced Question Creator
  │     │
  │     ├─→ Question #1 (Auto-loaded)
  │     │     │
  │     │     ├─→ Type question text
  │     │     ├─→ Select type & difficulty
  │     │     ├─→ Fill options A, B
  │     │     ├─→ Optionally add C, D
  │     │     ├─→ Mark correct answer (click radio)
  │     │     ├─→ Optionally add explanation
  │     │     └─→ Optionally add image
  │     │
  │     ├─→ Add More Questions
  │     │     │
  │     │     ├─→ Click "+ Add Question"
  │     │     ├─→ New card appears
  │     │     ├─→ Fill same as above
  │     │     └─→ Repeat as needed
  │     │
  │     ├─→ Use Advanced Features
  │     │     │
  │     │     ├─→ Duplicate (📋) - Copy question
  │     │     ├─→ Delete (🗑️) - Remove question
  │     │     ├─→ Reorder - Drag & drop (future)
  │     │     └─→ Preview - See student view (future)
  │     │
  │     └─→ Save All Questions
  │           │
  │           ├─→ Validation check
  │           ├─→ AJAX submission
  │           ├─→ Success notification
  │           └─→ Redirect to question list
  │
  └─→ Question List Page
        │
        └─→ See all created questions
```

## 📝 Field Validation Rules

### Question Text
- ✅ Required
- ✅ Min length: 10 characters
- ✅ Max length: 1000 characters
- ❌ Cannot be empty

### Options
- ✅ Option A: Required
- ✅ Option B: Required
- ⚪ Option C: Optional
- ⚪ Option D: Optional
- ✅ Min 2 options total
- ✅ Max 4 options total
- ✅ Each option max 500 characters

### Correct Answer
- ✅ Required
- ✅ Must be one of filled options
- ❌ Cannot be empty option

### Difficulty
- ✅ Required
- ✅ Default: Medium
- ✅ Options: Easy, Medium, Hard

### Type
- ✅ Required
- ✅ Default: Multiple Choice
- ✅ Options: Multiple Choice, True/False, Calculation

### Explanation
- ⚪ Optional
- ✅ Max 2000 characters

## 🎉 Success Indicators

Users know they're successful when:
- ✅ Green checkmark on correct answer radio
- ✅ Blue highlight on active difficulty
- ✅ Card border turns blue when focused
- ✅ "Save All Questions" button is enabled
- ✅ Toast notification shows "X questions saved!"
- ✅ Redirect to question list occurs

---

**Use this guide to understand and explain the enhanced question creator interface!**
