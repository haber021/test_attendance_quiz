# Admin Panel Visualization - Quiz/Exam Scoring

## 🎮 Game Session Admin Panel

**URL**: `/admin/attendance/gamesession/`

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ GAME SESSION ADMIN                                                    [+ Add]   │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│ Action: [Export selected as CSV (1 question = 1 point) ▼]  [Go]               │
│                                                                                 │
│ Filters:                                                                        │
│ ┌─────────────┐                                                                │
│ │ By Subject  │  Filter by subject, date, student, etc.                       │
│ │ By Date     │                                                                │
│ │ By Correct  │                                                                │
│ └─────────────┘                                                                │
│                                                                                 │
│ ┌───┬──────────────┬──────────┬────────────┬──────┬───────────┬──────────────┐│
│ │☑  │ Student      │ Subject  │ Question   │Correct│Quiz Points│  Answered    ││
│ ├───┼──────────────┼──────────┼────────────┼──────┼───────────┼──────────────┤│
│ │☐  │ John Doe     │ BSCS101  │What is...  │  ✅  │    1      │ 2026-02-02   ││
│ │☐  │ Jane Smith   │ BSCS101  │Define...   │  ❌  │    0      │ 2026-02-02   ││
│ │☐  │ Bob Wilson   │ BSCS102  │Which...    │  ✅  │    1      │ 2026-02-01   ││
│ │☐  │ Alice Brown  │ BSCS101  │What is...  │  ✅  │    1      │ 2026-02-01   ││
│ └───┴──────────────┴──────────┴────────────┴──────┴───────────┴──────────────┘│
│                                                                                 │
│ 📊 SHOWING: Individual question attempts with 1 point per correct answer       │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘

EXPORT OPTIONS:
┌─────────────────────────────────────────────────────────────┐
│ 📄 CSV Export                                               │
│ ✓ Student Name, RFID ID                                     │
│ ✓ Subject, Question                                         │
│ ✓ Quiz Points (1 = Correct, 0 = Wrong)                     │
│ ✓ Game Score (separate dinosaur game score)                │
│ ✓ Time Taken, Date/Time                                     │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ 📑 PDF Export                                               │
│ ✓ Professional report format                                │
│ ✓ Student summary table                                     │
│ ✓ Quiz points by student                                    │
│ ✓ Color-coded headers                                       │
│ ✓ Date/time stamp                                           │
└─────────────────────────────────────────────────────────────┘
```

---

## 📝 Quiz Attempt Admin Panel

**URL**: `/admin/attendance/quizattempt/`

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ QUIZ ATTEMPT ADMIN                                                   [+ Add]    │
├─────────────────────────────────────────────────────────────────────────────────┤
│                                                                                 │
│ Action: [Export selected as CSV (Exam Scores) ▼]  [Go]                        │
│                                                                                 │
│ Filters:                                                                        │
│ ┌─────────────┐                                                                │
│ │ By Subject  │  Filter by subject, folder, date                              │
│ │ By Folder   │                                                                │
│ │ By Date     │                                                                │
│ └─────────────┘                                                                │
│                                                                                 │
│ ┌───┬──────────────┬──────────┬──────────────┬──────────┬─────────┬──────────┐│
│ │☑  │ Student      │ Subject  │ Folder       │Exam Score│Accuracy │ Attempts ││
│ ├───┼──────────────┼──────────┼──────────────┼──────────┼─────────┼──────────┤│
│ │☐  │ John Doe     │ BSCS101  │ Week 5 Quiz  │   8/10   │  80.0%  │    3     ││
│ │☐  │ Jane Smith   │ BSCS101  │ Week 5 Quiz  │   9/10   │  90.0%  │    2     ││
│ │☐  │ Bob Wilson   │ BSCS102  │ Midterm Exam │  15/20   │  75.0%  │    1     ││
│ │☐  │ Alice Brown  │ BSCS101  │ Week 5 Quiz  │  10/10   │ 100.0%  │    5     ││
│ └───┴──────────────┴──────────┴──────────────┴──────────┴─────────┴──────────┘│
│                                                                                 │
│ 📊 SHOWING: Complete quiz/exam scores with total points earned                 │
│                                                                                 │
└─────────────────────────────────────────────────────────────────────────────────┘

EXPORT OPTIONS:
┌─────────────────────────────────────────────────────────────┐
│ 📄 CSV Export (Exam Scores)                                 │
│ ✓ Student Name, RFID ID, Course, Section                   │
│ ✓ Subject, Folder                                           │
│ ✓ Exam Score (e.g., "8/10")                                │
│ ✓ Correct Answers, Total Questions                         │
│ ✓ Accuracy Percentage                                       │
│ ✓ Attempt Count, Last Attempt Date                         │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ 📑 PDF Export (Exam Scores)                                 │
│ ✓ Title: "Quiz/Exam Scores Report"                         │
│ ✓ "(1 Question = 1 Point)" label                           │
│ ✓ Student summary table                                     │
│ ✓ Exam score in X/Y format                                 │
│ ✓ Professional formatting                                   │
└─────────────────────────────────────────────────────────────┘
```

---

## 📋 Detail View - Game Session

**When you click on a game session:**

```
┌─────────────────────────────────────────────────────────────┐
│ GAME SESSION DETAILS                                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│ SESSION INFORMATION                                         │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Student:      John Doe (2021-0001)                      │ │
│ │ Subject:      BSCS101 - Introduction to Programming     │ │
│ │ Answered at:  February 2, 2026, 2:30 PM                 │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                             │
│ QUESTION DETAILS                                            │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Question: What is the purpose of the main() function?  │ │
│ │                                                          │ │
│ │ Options:                                                 │ │
│ │ A: To print output                                       │ │
│ │ B: To start program execution                            │ │
│ │ C: To end the program                                    │ │
│ │ D: To declare variables                                  │ │
│ │                                                          │ │
│ │ Correct Answer: B                                        │ │
│ │ Student Answer: ✅ Correct                               │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                             │
│ SCORING                                                     │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Quiz Points:         1 (1 = Correct)                    │ │
│ │ Game Score:          450 (dinosaur game)                │ │
│ │ Time Taken:          5.2 seconds                        │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                             │
│                              [Delete] [Back to list]        │
└─────────────────────────────────────────────────────────────┘
```

---

## 📋 Detail View - Quiz Attempt

**When you click on a quiz attempt:**

```
┌─────────────────────────────────────────────────────────────┐
│ QUIZ ATTEMPT DETAILS                                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│ STUDENT & QUIZ INFORMATION                                  │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Student:  John Doe (2021-0001)                          │ │
│ │ Subject:  BSCS101 - Introduction to Programming         │ │
│ │ Folder:   Week 5 Quiz - Functions & Loops               │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                             │
│ ATTEMPT STATISTICS                                          │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ Attempt Count:           3                              │ │
│ │                                                          │ │
│ │ Exam Score:              8/10 ⭐                        │ │
│ │ (1 pt/question)          (8 correct out of 10)          │ │
│ │                                                          │ │
│ │ Highest Score:           8 points                       │ │
│ │ Total Questions:         10                             │ │
│ │ Correct Answers:         8                              │ │
│ │ Accuracy:                80.0%                          │ │
│ │                                                          │ │
│ │ Last Attempt:            February 2, 2026, 2:45 PM      │ │
│ └─────────────────────────────────────────────────────────┘ │
│                                                             │
│                              [Delete] [Back to list]        │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 Sample Export - CSV Format

**game_sessions_20260202_143000.csv**
```csv
Student Name,RFID ID,Subject,Question,Correct Answer,Student Answer,Quiz Points (1=Correct),Game Score,Time Taken (s),Answered At
John Doe,RF001,BSCS101 - Intro to Programming,What is Python?,A,Correct,1,450,5.2,2026-02-02 14:30:15
Jane Smith,RF002,BSCS101 - Intro to Programming,Define variable,B,Wrong,0,320,8.5,2026-02-02 14:32:20
Bob Wilson,RF003,BSCS102 - Data Structures,What is array?,C,Correct,1,520,4.8,2026-02-01 10:15:30
```

**quiz_attempts_20260202_143000.csv**
```csv
Student Name,RFID ID,Course,Section,Subject,Folder,Exam Score,Correct Answers,Total Questions,Accuracy %,Attempt Count,Last Attempt
John Doe,RF001,BSCS,A,BSCS101 - Intro to Programming,Week 5 Quiz,8/10,8,10,80.0%,3,2026-02-02 14:30:00
Jane Smith,RF002,BSCS,A,BSCS101 - Intro to Programming,Week 5 Quiz,9/10,9,10,90.0%,2,2026-02-02 14:35:00
Bob Wilson,RF003,BSCS,B,BSCS102 - Data Structures,Midterm Exam,15/20,15,20,75.0%,1,2026-02-01 10:15:00
```

---

## 📄 Sample Export - PDF Format

**Game Sessions PDF**
```
╔══════════════════════════════════════════════════════════════╗
║     Game Session Quiz Scores Report (1 Question = 1 Point)  ║
║              Generated: February 2, 2026 2:30 PM            ║
╚══════════════════════════════════════════════════════════════╝

┌────────────────────────────────────────────────────────────┐
│ Student Name    │ RFID   │ Subject │ Total │ Correct │ Points│
├────────────────────────────────────────────────────────────┤
│ John Doe        │ RF001  │ BSCS101 │  10   │    8    │   8   │
│ Jane Smith      │ RF002  │ BSCS101 │  10   │    9    │   9   │
│ Bob Wilson      │ RF003  │ BSCS102 │  20   │   15    │  15   │
└────────────────────────────────────────────────────────────┘
```

**Quiz Attempts PDF**
```
╔══════════════════════════════════════════════════════════════╗
║    Quiz/Exam Scores Report (1 Question = 1 Point)          ║
║              Generated: February 2, 2026 2:30 PM            ║
╚══════════════════════════════════════════════════════════════╝

┌─────────────────────────────────────────────────────────────┐
│ Student     │ RFID  │ Subject │ Folder  │ Exam Score│ Acc.  │
├─────────────────────────────────────────────────────────────┤
│ John Doe    │ RF001 │ BSCS101 │ Week 5  │   8/10    │ 80.0% │
│ Jane Smith  │ RF002 │ BSCS101 │ Week 5  │   9/10    │ 90.0% │
│ Bob Wilson  │ RF003 │ BSCS102 │ Midterm │  15/20    │ 75.0% │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎯 Key Features

### Column Highlights

**Game Session List:**
- ✅ **Quiz Points**: Shows 1 for correct, 0 for wrong
- 📊 Clear visual indicator of scoring
- 🎮 Separate from game score

**Quiz Attempt List:**
- ✅ **Exam Score**: Shows "X/Y" format (e.g., "8/10")
- 📈 Accuracy percentage
- 🔄 Attempt count tracking

### Action Buttons
- 📤 **Export as CSV**: Spreadsheet-friendly format
- 📑 **Export as PDF**: Professional reports
- 🔍 **View Details**: Click any row for full information

---

**Updated**: February 2, 2026
**Version**: 1.0
