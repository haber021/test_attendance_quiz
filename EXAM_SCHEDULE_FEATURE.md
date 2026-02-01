# Exam/Quiz Scheduling Feature

## Overview
This feature allows advisers and staff to schedule exams/quizzes with automatic email notifications to all enrolled students.

## Features

### 1. **Schedule Exams/Quizzes**
- Set date and time when exam/quiz becomes available
- Optional deadline date and time
- Support for multiple assessment types: Quiz, Exam, Midterm Exam, Final Exam
- Link to specific subjects and question folders

### 2. **Automatic Email Notifications**
- Automatically sends email notifications to all students enrolled in the subject
- Email includes:
  - Assessment title and type
  - Subject information
  - Available date and time
  - Deadline (if set)
  - Instructions/description
- Tracks notification status (sent/not sent)
- Records number of students notified

### 3. **User-Friendly Interface**
- Access via: `http://127.0.0.1:8000/questions/setup/?schedule_exam=1`
- Or click "Schedule Exam/Quiz" button on the question setup page
- Shows recent schedules with notification status
- Easy toggle between adding questions and scheduling exams

## How to Use

### Creating an Exam Schedule

1. **Navigate to Question Setup Page**
   - Go to `http://127.0.0.1:8000/questions/setup/`
   - Click "Schedule Exam/Quiz" button

2. **Fill in the Form**
   - **Assessment Type**: Select Quiz, Exam, Midterm, or Final Exam
   - **Subject**: Choose the subject (only enrolled students will be notified)
   - **Folder** (Optional): Select a question folder if applicable
   - **Title**: Enter exam/quiz title (e.g., "Week 5 Quiz", "Midterm Exam")
   - **Description** (Optional): Add instructions or notes for students
   - **Available Date & Time**: When the exam/quiz opens
   - **Deadline Date & Time** (Optional): When the exam/quiz closes
   - **Active**: Check to make the schedule active

3. **Submit and Send Notifications**
   - Click "Schedule & Send Notifications"
   - The system will:
     - Save the exam schedule
     - Automatically send email notifications to all enrolled students
     - Display success/failure messages

### Viewing Schedules

- Recent schedules are displayed on the exam scheduling page
- Shows notification status for each schedule
- Access full list via Django Admin panel

### Managing via Admin Panel

Access the admin panel at `http://127.0.0.1:8000/admin/`

**Admin Features:**
- View all exam schedules
- Filter by type, subject, date, notification status
- Search by title, description, subject
- Bulk actions:
  - Send notifications (for schedules not yet sent)
  - Activate/deactivate schedules
- Edit or delete schedules

## Email Notification Details

### Who Receives Notifications?
- All students enrolled in the subject via `StudentSubject` relationship
- Only students with `email_opt_in=True`

### Email Content Includes:
- Assessment type (Quiz/Exam/Midterm/Final)
- Subject code and name
- Title of the assessment
- Available date and time (formatted)
- Deadline (if set)
- Instructions/description (if provided)
- Question folder/topic (if specified)

### Notification Tracking:
- `notification_sent`: Boolean flag
- `notification_sent_at`: Timestamp when sent
- `students_notified_count`: Number of successful deliveries

## Database Schema

### ExamSchedule Model Fields:
- `subject`: ForeignKey to Subject
- `folder`: ForeignKey to QuestionFolder (optional)
- `exam_type`: Choice field (quiz, exam, midterm, final)
- `title`: CharField (200 chars)
- `description`: TextField (optional)
- `available_date`: DateField
- `available_time`: TimeField
- `deadline_date`: DateField (optional)
- `deadline_time`: TimeField (optional)
- `notification_sent`: BooleanField
- `notification_sent_at`: DateTimeField (auto)
- `students_notified_count`: IntegerField
- `is_active`: BooleanField
- `created_by`: ForeignKey to User
- `created_at`: DateTimeField (auto)
- `updated_at`: DateTimeField (auto)

## API Methods

### Model Methods:
- `get_scheduled_datetime()`: Returns datetime object for scheduled date/time
- `is_available_now()`: Checks if exam/quiz is currently available based on date/time and deadline

### Email Function:
```python
send_exam_notification_emails(exam_schedule, silent=False, max_workers=5)
```
- Sends notifications to all enrolled students
- Returns: `(success_count, failed_count, results)`
- Automatically updates notification status

## Permissions

- **Advisers**: Can only schedule exams for subjects they manage
- **Staff/Superusers**: Can schedule exams for all subjects
- **Students**: Cannot access exam scheduling (read-only via game interface)

## Testing

### Test the Feature:
1. Create a subject with enrolled students
2. Navigate to `http://127.0.0.1:8000/questions/setup/?schedule_exam=1`
3. Create an exam schedule
4. Verify email notifications are sent
5. Check admin panel for notification status

### Sample Test Data:
- Create test students with valid emails
- Enroll students in a test subject
- Schedule a quiz for tomorrow
- Confirm emails are received

## Troubleshooting

### Notifications Not Sending?
- Verify email settings in `settings.py`
- Check that students have `email_opt_in=True`
- Ensure students are enrolled in the subject
- Check EmailLog model for error messages

### Students Not Receiving Emails?
- Verify student email addresses are correct
- Check spam/junk folders
- Ensure `email_opt_in` is enabled for students
- Verify StudentSubject enrollment exists

## Future Enhancements

Potential improvements:
- Scheduled/delayed notifications (send X days before)
- Reminder notifications before deadline
- SMS notifications (if integrated)
- Integration with calendar systems
- Student confirmation/acknowledgment tracking
- Multiple notification channels

## Files Modified

1. **models.py**: Added `ExamSchedule` model
2. **forms.py**: Added `ExamScheduleForm`
3. **views.py**: Updated `question_setup` view
4. **email_utils.py**: Added `send_exam_notification_emails` function
5. **admin.py**: Registered `ExamScheduleAdmin`
6. **templates/attendance/question_setup.html**: Added exam scheduling UI
7. **Migration**: `0055_examschedule.py`

## Support

For issues or questions:
- Check Django logs for error messages
- Review EmailLog entries in admin panel
- Verify email configuration in settings
- Ensure database migrations are applied
