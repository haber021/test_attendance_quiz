# Student Auto-Logout Feature - Implementation Summary

## Overview
Implemented automatic logout functionality for student accounts after 10 minutes of inactivity.

## Changes Made

### 1. New Middleware: `StudentAutoLogoutMiddleware` 
**File:** `core/middleware.py`

- Tracks student session activity with `last_activity` timestamp
- Only applies to students (not admin/staff/advisers)
- Automatically logs out students after 10 minutes (600 seconds) of inactivity
- Redirects to student login page with an informative message

### 2. Middleware Registration
**File:** `core/settings.py`

- Added `StudentAutoLogoutMiddleware` to the MIDDLEWARE list
- Positioned after `AuthenticationMiddleware` to ensure user authentication is available

### 3. Student Login Updates
**File:** `attendance/views.py`

- Modified `student_login()` function to:
  - Display auto-logout warning message when student is logged out due to inactivity
  - Initialize `last_activity` session variable when student logs in successfully
  - Applied to both login paths (existing user and new user creation)

## How It Works

1. **Student Logs In:**
   - Session variable `last_activity` is set to current timestamp

2. **During Active Session:**
   - Every request updates `last_activity` to current time
   - Student can continue using the system without interruption

3. **After 10 Minutes of Inactivity:**
   - Middleware detects inactivity duration > 600 seconds
   - Student is automatically logged out
   - Session flag `auto_logged_out` is set
   - Student is redirected to login page

4. **On Next Login:**
   - Warning message displayed: "You were automatically logged out due to 10 minutes of inactivity."
   - Student can log in again normally

## Features

✅ **Student-Only:** Only affects student accounts, not admin or adviser accounts  
✅ **Activity Tracking:** Updates on every request to track active usage  
✅ **User-Friendly:** Clear message explaining why they were logged out  
✅ **Automatic:** No configuration needed - works immediately  
✅ **Secure:** Prevents unauthorized access if student leaves device unattended  

## Testing

To test the feature:

1. Log in as a student using RFID ID
2. Wait for 10 minutes without any activity (no page refreshes, no clicks)
3. Try to navigate or refresh the page
4. You should be automatically logged out and redirected to login page
5. See the inactivity warning message on the login page

## Configuration

Current timeout: **10 minutes (600 seconds)**

To change the timeout, edit line in `core/middleware.py`:
```python
if inactive_duration.total_seconds() > 600:  # Change 600 to desired seconds
```

For example:
- 5 minutes: `300`
- 15 minutes: `900`
- 30 minutes: `1800`
