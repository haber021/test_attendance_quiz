# Shuffle Questions Feature

## Overview
The **Shuffle Questions** feature allows instructors/advisers to randomize the order of questions in a folder for each enrolled student. This prevents students from seeing questions in the same order, enhancing quiz integrity.

## How It Works

### 1. **Student-Specific Shuffling**
- Each student enrolled in a subject gets a unique, randomized question order
- Questions are shuffled individually per student
- The shuffle order is stored in the database for consistency

### 2. **Database Model**
**StudentQuestionOrder** model stores:
- `student` - The student who receives this order
- `folder` - The question folder being shuffled
- `question` - The specific question
- `position` - The position/order number for this student
- `created_at` - Timestamp of when shuffle was created

### 3. **Access & Permissions**
Only users with the following permissions can shuffle questions:
- Superusers (admin)
- Staff members
- Advisers (for subjects they manage)

## How to Use

### From the Folders Page (http://127.0.0.1:8000/folders/)

1. **Navigate to Folder List**
   - Go to http://127.0.0.1:8000/folders/
   - You'll see all question folders with their details

2. **Click Shuffle Button**
   - In the "Actions" column, click the shuffle icon (🔀)
   - This opens the "Shuffle Questions" modal

3. **Review Information**
   The modal shows:
   - Folder name
   - Subject code and name
   - Number of active questions
   - Important notes about the shuffle process

4. **Confirm Shuffle**
   - Click "Shuffle Now" button
   - The system will:
     - Get all active questions in the folder
     - Get all students enrolled in the subject
     - Create a unique random order for each student
     - Save the orders to the database

5. **Success Confirmation**
   - You'll see a success message like:
     > "Successfully shuffled 25 questions for 30 enrolled student(s) in CIS204B - Object-Oriented Programming!"

## Requirements

### Minimum Questions
- **At least 2 active questions** are required to shuffle
- If fewer than 2 questions exist, you'll see a warning message

### Enrolled Students
- **At least 1 student** must be enrolled in the subject
- If no students are enrolled, you'll see a warning message
- Only currently enrolled students receive shuffle orders

## Important Notes

1. **Previous Orders Replaced**
   - When you shuffle again, previous shuffle orders for that folder are deleted
   - New random orders are created for all currently enrolled students

2. **Only Active Questions**
   - Only questions marked as "active" (`is_active=True`) are included in the shuffle
   - Inactive questions are skipped

3. **Per-Subject Enrollment**
   - Only students enrolled in the specific subject get shuffled orders
   - Enrollment is checked via the `StudentSubject` model

4. **Persistence**
   - Shuffle orders are saved in the database
   - They persist across sessions until you shuffle again

## Technical Details

### URL Endpoint
```
POST /folders/<folder_id>/shuffle/
```

### View Function
```python
@login_required
@user_passes_test(lambda u: u.is_staff or hasattr(u, 'adviser_profile'))
def folder_shuffle_questions(request, pk)
```

### Database Table
- **Table**: `attendance_studentquestionorder`
- **Indexes**: 
  - `(student, folder, position)` - For fast lookups
  - `(student, folder, question)` - Ensures uniqueness

### Admin Interface
- Available at `/admin/attendance/studentquestionorder/`
- View and manage shuffle orders
- Filter by subject, folder, or creation date
- Search by student name/ID, folder name, or question text

## Example Scenarios

### Scenario 1: Quiz 1 for CIS204B
- **Folder**: Quiz 1
- **Subject**: CIS204B - OOP
- **Questions**: 20 active questions
- **Enrolled Students**: 35 students

**Result**: Each of the 35 students gets a unique order of the 20 questions.

### Scenario 2: Re-shuffle Before Exam
- **Action**: Instructor wants to re-randomize before the final exam
- **Process**: Click shuffle button again
- **Result**: All previous orders deleted, new random orders created for all 35 students

### Scenario 3: New Student Enrolls
- **Situation**: Student enrolls after initial shuffle
- **Solution**: Shuffle again to include the new student
- **Result**: All students (including new one) get fresh random orders

## Benefits

1. **Enhanced Academic Integrity**
   - Prevents students from sharing question order
   - Each student sees unique sequence

2. **Fair Assessment**
   - All students get the same questions
   - Just in different order

3. **Easy Management**
   - One-click shuffle for entire class
   - No manual ordering needed

4. **Audit Trail**
   - Shuffle orders stored with timestamps
   - Can track when shuffles were performed

## Troubleshooting

### "Needs at least 2 active questions"
- **Cause**: Folder has 0 or 1 active questions
- **Solution**: Add more questions to the folder or activate existing ones

### "No students enrolled"
- **Cause**: No students registered for the subject
- **Solution**: Ensure students are enrolled in the subject via StudentSubject records

### "You don't have permission"
- **Cause**: User is not staff, superuser, or adviser for this subject
- **Solution**: Contact an administrator to grant proper permissions

## Future Enhancements (Potential)

1. **Automatic Shuffle on Quiz Start**
   - Shuffle when student begins quiz (if no order exists)

2. **Schedule-Based Shuffling**
   - Auto-shuffle at specific date/time

3. **Question Pool Selection**
   - Randomly select X questions from Y available

4. **Difficulty-Based Shuffling**
   - Maintain difficulty progression while randomizing

## Related Features

- **Question Folders** - Organize questions by topic/exam
- **Folder Management** - Create, edit, duplicate folders
- **Student Enrollment** - Manage which students can take quizzes
- **Quiz Attempts** - Track student progress and scores

---

**Version**: 1.0  
**Date**: February 6, 2026  
**Module**: attendance (Folder Management)
