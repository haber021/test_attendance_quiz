# Quick Start: Exam/Quiz Scheduling

## Access the Feature

Visit: **http://127.0.0.1:8000/questions/setup/?schedule_exam=1**

Or:
1. Go to `http://127.0.0.1:8000/questions/setup/`
2. Click the **"Schedule Exam/Quiz"** button in the top right

## Create Your First Exam Schedule

### Step 1: Fill in Basic Information
- **Assessment Type**: Choose from:
  - Quiz
  - Exam
  - Midterm Exam
  - Final Exam

### Step 2: Select Subject and Folder
- **Subject** (Required): Select the subject for this assessment
  - Only students enrolled in this subject will receive notifications
- **Folder** (Optional): Select a question folder if you want to link to specific questions

### Step 3: Add Details
- **Title** (Required): Give your assessment a clear name
  - Examples: "Week 5 Quiz", "Midterm Exam", "Chapter 1-3 Test"
- **Description** (Optional): Add any instructions or notes for students
  - Example: "Bring a calculator. Open book exam."

### Step 4: Set Schedule
- **Available Date** (Required): When students can start taking the exam
- **Available Time** (Required): What time the exam opens
- **Deadline Date** (Optional): Last day to take the exam
- **Deadline Time** (Optional): Exact time when exam closes

### Step 5: Submit
- Make sure **"Active"** is checked
- Click **"Schedule & Send Notifications"**

## What Happens Next?

1. ✅ Exam schedule is saved to the database
2. 📧 Email notifications are automatically sent to all enrolled students
3. ✅ Success message shows how many students were notified
4. 📊 Schedule appears in the "Recent Schedules" list

## Example Email Students Receive

```
Subject: Quiz Scheduled: Week 5 Quiz - CS101

Dear Student,

This is to inform you that a quiz has been scheduled for CS101 - Introduction to Computer Science.

📋 Assessment Details:
   • Title: Week 5 Quiz
   • Type: Quiz
   • Subject: CS101 - Introduction to Computer Science
   • Available Date: February 15, 2026
   • Available Time: 09:00 AM
   • Deadline: February 17, 2026 at 11:59 PM
   • Topic/Folder: Chapter 5 - Data Structures

📝 Instructions:
Please review all lecture materials from Chapter 5 before taking the quiz.

Please make sure to prepare accordingly and take the quiz on or after the scheduled time.

Good luck!
```

## Viewing Your Schedules

### On the Scheduling Page
- Recent 10 schedules are shown below the form
- Green check = Notification sent ✅
- Orange warning = Not sent yet ⚠️

### In Admin Panel
1. Go to `http://127.0.0.1:8000/admin/`
2. Click **"Exam Schedules"**
3. View, edit, or delete schedules
4. Use filters to find specific schedules

## Common Tasks

### Resend Notifications
If notification failed:
1. Go to Admin panel → Exam Schedules
2. Select the schedule(s)
3. Choose "Send notifications to enrolled students" from Actions dropdown
4. Click "Go"

### Edit a Schedule
1. Go to Admin panel → Exam Schedules
2. Click on the schedule title
3. Make your changes
4. Save

**Note**: Editing doesn't automatically resend notifications

### Deactivate a Schedule
1. Go to Admin panel → Exam Schedules
2. Select the schedule(s)
3. Choose "Deactivate selected schedules" from Actions
4. Click "Go"

## Tips

✅ **Best Practices:**
- Schedule exams at least 1 day in advance
- Include clear instructions in the description
- Set realistic deadlines
- Always check notification status after scheduling

⚠️ **Important Notes:**
- Only students with `email_opt_in=True` receive emails
- Students must be enrolled in the subject via StudentSubject
- Notifications are sent immediately upon creation
- You cannot unsend notifications (be careful!)

## Troubleshooting

### "No students notified"
**Possible causes:**
- No students enrolled in the subject
- All students have `email_opt_in=False`
- Email configuration issue

**Solution:**
1. Check StudentSubject enrollments
2. Verify student email settings
3. Check email configuration in Django settings

### "Failed to send notifications"
**Possible causes:**
- Email server not configured
- Invalid student email addresses
- Network/firewall issues

**Solution:**
1. Check Django logs for specific errors
2. Verify EMAIL_HOST settings in settings.py
3. Test with a single student first

## Quick Reference

| Action | URL |
|--------|-----|
| Schedule Exam | `http://127.0.0.1:8000/questions/setup/?schedule_exam=1` |
| Add Questions | `http://127.0.0.1:8000/questions/setup/` |
| View All Schedules | `http://127.0.0.1:8000/admin/attendance/examschedule/` |
| Question List | `http://127.0.0.1:8000/questions/` |

## Need Help?

Refer to [EXAM_SCHEDULE_FEATURE.md](EXAM_SCHEDULE_FEATURE.md) for detailed documentation.
