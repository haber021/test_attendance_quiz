# Quick Start: Export Quiz/Exam Scores (1 Question = 1 Point)

## 🎯 Quick Access

### Game Session Scores
**URL**: `https://7m700w9b-8000.asse.devtunnels.ms/admin/attendance/gamesession/`

View individual question attempts with quiz points (1 point per correct answer).

### Quiz Attempt Scores  
**URL**: `https://7m700w9b-8000.asse.devtunnels.ms/admin/attendance/quizattempt/`

View complete quiz/exam scores showing total points earned.

---

## 📊 How to Export Scores

### Method 1: Export Game Sessions (Individual Questions)

1. **Navigate to Game Sessions**
   ```
   Admin Panel → ATTENDANCE → Game sessions
   ```

2. **Filter Your Data** (Optional)
   - By Subject
   - By Student
   - By Date
   - By Correct/Wrong

3. **Select Sessions**
   - Check the box next to sessions you want to export
   - Or check the top box to select all

4. **Choose Export Action**
   - From the "Action" dropdown, select:
     - **"Export selected as CSV"** → Spreadsheet format
     - **"Export selected as PDF"** → Professional report
   - Click "Go"

5. **Download File**
   - File downloads automatically
   - Filename format: `game_sessions_20260202_143000.csv/pdf`

**CSV Contains:**
- Student Name, RFID ID
- Subject
- Question Text
- Correct Answer
- **Quiz Points** (1 = Correct, 0 = Wrong)
- Game Score (dinosaur game)
- Time Taken
- Date/Time

**PDF Contains:**
- Summary statistics
- Student performance table
- Quiz points per student
- Professional formatting

---

### Method 2: Export Quiz Attempts (Complete Exam Scores)

1. **Navigate to Quiz Attempts**
   ```
   Admin Panel → ATTENDANCE → Quiz attempts
   ```

2. **Filter Your Data** (Optional)
   - By Subject
   - By Folder (Quiz name)
   - By Student
   - By Date

3. **Select Attempts**
   - Check boxes for attempts to export
   - Or select all

4. **Choose Export Action**
   - From "Action" dropdown:
     - **"Export selected as CSV (Exam Scores)"**
     - **"Export selected as PDF (Exam Scores)"**
   - Click "Go"

5. **Download File**
   - Filename format: `quiz_attempts_20260202_143000.csv/pdf`

**CSV Contains:**
- Student Name, RFID ID
- Course, Section
- Subject, Folder
- **Exam Score** (e.g., "8/10")
- Correct Answers
- Total Questions
- Accuracy Percentage
- Attempt Count
- Last Attempt Date

**PDF Contains:**
- Title: "Quiz/Exam Scores Report (1 Question = 1 Point)"
- Student name and RFID
- Subject and quiz folder
- **Exam Score** (X/Y format)
- Accuracy percentage
- Number of attempts

---

## 🎓 Understanding the Scores

### Quiz Points (Game Sessions)
Each game session record shows **1 question answered**:
- ✅ Correct answer = **1 point**
- ❌ Wrong answer = **0 points**

**Example:**
```
Student: John Doe
Question: "What is Python?"
Answer: Correct
Quiz Points: 1
```

### Exam Score (Quiz Attempts)
Complete quiz results showing **total score**:
- Format: **"Correct/Total"** (e.g., "8/10")
- Each correct answer = 1 point
- Maximum score = Number of questions

**Example:**
```
Student: Jane Smith
Quiz: Week 5 Python Basics
Questions Answered: 10
Correct Answers: 8
Exam Score: 8/10
Points Earned: 8 points
Accuracy: 80%
```

---

## 📁 File Locations

Downloaded files save to your default Downloads folder:
- **Windows**: `C:\Users\YourName\Downloads\`
- **Mac**: `/Users/YourName/Downloads/`

---

## 💡 Tips & Tricks

### Filter Before Exporting
- **By Date**: Export only recent quizzes
- **By Subject**: Get scores for specific course
- **By Student**: Track individual performance
- **By Folder**: Export specific quiz results

### What to Export
- **Game Sessions**: When you need individual question breakdown
- **Quiz Attempts**: When you need overall exam scores

### Best Practices
1. **Filter first** to get only the data you need
2. **Use PDF** for reports to share with others
3. **Use CSV** to import into Excel/Google Sheets for analysis
4. **Export regularly** to track student progress over time

---

## 🔒 Permissions

### Who Can Export:
- ✅ **Superusers**: Can export all data
- ✅ **Advisers**: Can export data for their assigned students
- ❌ **Students**: Cannot export (view only their own scores)

---

## 📈 Example Use Cases

### 1. Weekly Quiz Grades
```
1. Go to Quiz Attempts
2. Filter by Folder: "Week 5 Quiz"
3. Select all
4. Export as PDF
5. Share with class
```

### 2. Student Progress Report
```
1. Go to Quiz Attempts
2. Filter by Student: "John Doe"
3. Filter by Date: Last 30 days
4. Export as PDF
5. Send to student/parent
```

### 3. Subject Performance Analysis
```
1. Go to Quiz Attempts
2. Filter by Subject: "BSCS101"
3. Export as CSV
4. Open in Excel
5. Create charts and analysis
```

### 4. Question Difficulty Analysis
```
1. Go to Game Sessions
2. Filter by Question
3. View how many students got it right/wrong
4. Export as CSV for detailed analysis
```

---

## ✅ Verification

After exporting, check that:
- [x] Score format is "X/Y" (e.g., "8/10")
- [x] Each correct answer = 1 point
- [x] Total points = Number of correct answers
- [x] Accuracy percentage matches (correct/total * 100)

---

## 🆘 Troubleshooting

**Q: Export button is grayed out?**
- A: Make sure you selected at least one record (check the boxes)

**Q: Download didn't start?**
- A: Check your browser's download settings/permissions

**Q: PDF is blank?**
- A: Make sure the filtered records have data

**Q: Scores don't match?**
- A: Verify you're looking at the highest score attempt (students may have multiple attempts)

---

**Last Updated**: February 2, 2026
**Version**: 1.0
**Status**: ✅ Ready to Use
