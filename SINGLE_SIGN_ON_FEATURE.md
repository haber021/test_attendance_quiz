# Single Sign-On (SSO) Feature

## Overview
The Single Sign-On feature prevents multiple simultaneous logins for the same user account. When a student or staff member logs in from a new location or device, any previous active sessions are automatically terminated.

## How It Works

### 1. **Session Tracking**
- Every time a user logs in, a `UserActiveSession` record is created
- This record stores:
  - User information
  - Session key
  - IP address
  - Browser/device information (user agent)
  - Login timestamp
  - Last activity timestamp
  - Active status

### 2. **Previous Session Invalidation**
When a user logs in:
1. All previous active sessions for that user are found
2. The Django session is deleted from the database
3. The `UserActiveSession` is marked as inactive
4. Only the new session remains active

### 3. **Automatic Logout**
- `SingleSignOnMiddleware` checks every request
- If a user's session is not marked as active in the database, they are automatically logged out
- The user sees a message: "Your account has been logged in from another location. You have been logged out from this session."

## Implementation Details

### Models
**UserActiveSession** (`attendance/models.py`)
- Tracks all active and inactive user sessions
- Indexed for fast lookups by user and session_key
- Includes metadata like IP address and user agent

### Helper Functions (`attendance/views.py`)
1. **`invalidate_previous_sessions(user, current_session_key=None)`**
   - Finds all active sessions for a user
   - Deletes the Django sessions
   - Marks them as inactive

2. **`create_user_session(request, user)`**
   - Creates a new UserActiveSession record
   - Captures IP address and user agent
   - Marks session as active

3. **`get_client_ip(request)`**
   - Extracts the client's IP address from the request
   - Handles proxy headers (X-Forwarded-For)

### Middleware
**SingleSignOnMiddleware** (`core/middleware.py`)
- Runs on every request after authentication
- Checks if the current session is marked as active
- Automatically logs out users with inactive sessions
- Redirects to appropriate login page

### Login Views Updated
Both login views have been enhanced:
1. **`student_login`** - Student RFID login
2. **`login_view`** - Admin/Adviser/Staff login

Both now:
- Invalidate previous sessions before login
- Create a new session tracking record after login

### Logout View Updated
**`logout_view`** marks the session as inactive before logging out

## Admin Interface

### Monitoring Sessions
Navigate to **Admin Panel → User Active Sessions** to:
- View all active and inactive sessions
- See user type (Student/Adviser/Admin)
- Check IP addresses and login times
- Filter by active status and date

### Admin Actions
1. **Invalidate selected sessions** - Mark sessions as inactive (forces logout)
2. **Delete inactive sessions** - Clean up old session records

## User Experience

### For Students
- Login with RFID ID as usual
- If already logged in elsewhere, that session is terminated
- Can only have one active session at a time

### For Staff/Advisers/Admins
- Login with username/password as usual
- Previous sessions are automatically ended
- Only one active session allowed

### Session Conflict Message
When a user is logged out due to a new login:
```
"Your account has been logged in from another location. You have been logged out from this session."
```

## Security Benefits

1. **Prevents Account Sharing** - Users can't share credentials across multiple devices
2. **Reduces Security Risk** - Limits exposure if credentials are compromised
3. **Session Tracking** - Admins can monitor login locations and times
4. **Audit Trail** - All login activity is logged with IP addresses

## Technical Details

### Database Tables
- **UserActiveSession** - New table created by migration `0061_useractivesession`

### Settings Configuration
Middleware added to `core/settings.py`:
```python
'core.middleware.SingleSignOnMiddleware',
```

### Excluded Paths
The middleware doesn't check sessions for:
- `/login/` - Login pages
- `/logout/` - Logout page
- `/student-login/` - Student login page
- `/static/` - Static files
- `/media/` - Media files

## Testing the Feature

### Test Scenario 1: Student Login
1. Login as a student on one browser/device
2. Login as the same student on another browser/device
3. The first browser should be automatically logged out
4. Refresh the first browser - you'll see the logout message

### Test Scenario 2: Staff Login
1. Login as admin/adviser on one location
2. Login as the same user on another location
3. First session is terminated automatically

### Test Scenario 3: Admin Monitoring
1. Login to admin panel
2. Navigate to "User Active Sessions"
3. See all current active sessions
4. Use "Invalidate selected sessions" to force logout

## Maintenance

### Cleaning Up Old Sessions
Use the admin action "Delete inactive sessions" to remove old session records periodically.

### Monitoring Login Activity
Check the UserActiveSession table regularly to:
- Identify unusual login patterns
- Monitor concurrent login attempts
- Track user activity

## Future Enhancements

Potential improvements:
1. Email notifications when a new login occurs
2. Allow users to view their active sessions
3. Configurable setting to allow multiple sessions per user
4. Session timeout based on inactivity
5. Geographic location tracking with IP geolocation

## Troubleshooting

### Issue: User keeps getting logged out
- Check if middleware is enabled in settings
- Verify session is being created properly
- Check database for UserActiveSession records

### Issue: Multiple sessions still active
- Verify middleware is in correct position (after AuthenticationMiddleware)
- Check that `invalidate_previous_sessions()` is called on login
- Restart the server to reload middleware

### Issue: Migration errors
Run these commands:
```bash
python manage.py makemigrations
python manage.py migrate
```

## Database Migration

The feature requires migration **0061_useractivesession**. To apply:
```bash
python manage.py migrate attendance
```

Status: ✅ Migration applied successfully
