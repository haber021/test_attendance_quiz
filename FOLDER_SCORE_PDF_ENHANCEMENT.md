# Folder Score PDF Enhancement - Tab Switch & Screenshot Count

## Overview
Enhanced the folder score PDF download feature to include tab switch and screenshot violation counts for each student.

## Changes Made

### File: `attendance/views.py`
**Function:** `folder_download_scores_pdf()`

### 1. Added Violation Data Collection
- Added query to fetch `QuizViolation` records for students in the folder
- Aggregated tab switch and screenshot counts per student
- Created violation dictionary for efficient lookup

```python
# Get violation counts for each student in this folder
violation_stats = QuizViolation.objects.filter(
    folder=folder,
    student__in=[stat['student__id'] for stat in student_stats]
).values('student__id', 'violation_type').annotate(
    total_count=Sum('violation_count')
)
```

### 2. Updated Student Statistics
Each student now has:
- `tab_switches`: Total number of tab switch violations
- `screenshots`: Total number of screenshot attempt violations

### 3. Enhanced PDF Summary Section
Added two new rows to the summary statistics table:
- **Total Tab Switches**: Sum of all tab switch violations
- **Total Screenshots**: Sum of all screenshot violations
- Values are highlighted in red when violations exist

### 4. Enhanced Student Performance Table
Added two new columns:
- **Tab Switches**: Individual student's tab switch count (displayed in red)
- **Screenshots**: Individual student's screenshot attempt count (displayed in red)

The table now includes:
1. #
2. Student Name
3. RFID ID
4. Attempts
5. Score
6. Correct
7. Wrong
8. Accuracy
9. Avg Time (s)
10. **Tab Switches** ← NEW
11. **Screenshots** ← NEW

## URL
**Endpoint:** `/folders/<int:pk>/download-scores/`
**Name:** `folder_download_scores_pdf`

## Usage
1. Navigate to the folder list page at `/folders/`
2. Click on the "Download Scores" button for any folder
3. The PDF will now include:
   - Total violation counts in the summary section
   - Individual student violation counts in the performance table
   - Violations are highlighted in red for easy identification

## Benefits
- **Academic Integrity Monitoring**: Easily identify students with suspicious activity
- **Comprehensive Reporting**: All relevant data in one PDF
- **Visual Indicators**: Red text highlights violations for quick identification
- **Historical Tracking**: Permanent record of violation counts per quiz session

## Technical Details
- Uses `QuizViolation` model to track violations
- Supports both `tab_switch` and `screenshot` violation types
- Efficient database queries using aggregation
- Maintains existing PDF formatting and structure

## Testing
To test the feature:
1. Ensure you have students who have attempted quizzes in a folder
2. Create some test violations if needed
3. Download the score PDF from the folder list
4. Verify that violation counts appear correctly

## Notes
- Violations are folder-specific
- Only tab switches and screenshots are tracked in the PDF
- Other violation types (window blur, copy/paste) can be added if needed
