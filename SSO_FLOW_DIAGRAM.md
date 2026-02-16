# Single Sign-On Flow Diagram

## Login Flow with SSO Enforcement

```
┌─────────────────────────────────────────────────────────────────┐
│                    STUDENT ATTEMPTS LOGIN                        │
│                  (Browser A / Device A)                          │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│            1. User enters RFID ID (or username/password)         │
│               Django authenticates the credentials               │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│         2. BEFORE LOGIN: invalidate_previous_sessions()          │
│                                                                  │
│   ┌──────────────────────────────────────────────────────┐      │
│   │  Query: UserActiveSession.objects.filter(             │      │
│   │           user=user, is_active=True                   │      │
│   │         )                                             │      │
│   │                                                       │      │
│   │  For each previous session:                          │      │
│   │    - Delete Django session from database             │      │
│   │    - Mark UserActiveSession as inactive              │      │
│   │    - Log the invalidation                            │      │
│   └──────────────────────────────────────────────────────┘      │
│                                                                  │
│   Result: All previous sessions terminated ✓                    │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    3. Log in the user                            │
│                     login(request, user)                         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│            4. Create new session: create_user_session()          │
│                                                                  │
│   ┌──────────────────────────────────────────────────────┐      │
│   │  Create UserActiveSession:                           │      │
│   │    - user = current user                             │      │
│   │    - session_key = request.session.session_key       │      │
│   │    - ip_address = get_client_ip(request)             │      │
│   │    - user_agent = browser/device info                │      │
│   │    - is_active = True                                │      │
│   │    - login_at = now()                                │      │
│   └──────────────────────────────────────────────────────┘      │
│                                                                  │
│   Result: New session created and tracked ✓                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              5. Redirect to dashboard/student history            │
│                    User is now logged in ✓                       │
└─────────────────────────────────────────────────────────────────┘
```

## What Happens to Previous Session?

```
┌─────────────────────────────────────────────────────────────────┐
│           PREVIOUS SESSION (Browser B / Device B)                │
│                   Still showing logged in...                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│             User clicks a link or refreshes page                 │
│                    Request is sent to server                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              SingleSignOnMiddleware.process_request()            │
│                                                                  │
│   ┌──────────────────────────────────────────────────────┐      │
│   │  1. Check if user is authenticated                   │      │
│   │     ✓ User is authenticated                          │      │
│   │                                                       │      │
│   │  2. Get session_key from request                     │      │
│   │     session_key = "abc123xyz..."                     │      │
│   │                                                       │      │
│   │  3. Query database:                                  │      │
│   │     UserActiveSession.objects.filter(                │      │
│   │       session_key=session_key,                       │      │
│   │       user=request.user,                             │      │
│   │       is_active=True                                 │      │
│   │     ).exists()                                       │      │
│   │                                                       │      │
│   │     Result: False ✗ (session was invalidated)        │      │
│   └──────────────────────────────────────────────────────┘      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                  4. Session is NOT active!                       │
│                                                                  │
│   Actions:                                                       │
│   - Log out the user: logout(request)                           │
│   - Add warning message:                                        │
│     "Your account has been logged in from another location.     │
│      You have been logged out from this session."               │
│   - Redirect to login page                                      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    USER SEES LOGIN PAGE                          │
│                   With warning message ⚠️                        │
└─────────────────────────────────────────────────────────────────┘
```

## Timeline Visualization

```
Time →

Device A (First Login):
  ├─ [Login] ─────────► [Active Session Created] ─────────────────────┐
  │                                                                    │
  │                                                                    │
Device B (Second Login):                                              │
         ├─ [Login] ─────► [Device A Session Invalidated] ───────────┤
         │                 [New Active Session Created]               │
         │                                                             │
Device A (Continued):                                                 │
                    ├─ [User Clicks Page] ──► [Middleware Check] ────┘
                    │                         Session Not Active! ✗
                    │                         
                    └─► [Auto Logout] ──► [Redirect to Login] 
                        [Warning Message Shown]


Legend:
  ─────► Action/Event
  ├─     Timeline marker
  ✓      Success
  ✗      Failure/Invalidation
  ⚠️      Warning
```

## Middleware Check Flow

```
                    ┌────────────────────┐
                    │   User Request     │
                    └─────────┬──────────┘
                              │
                              ▼
                    ┌────────────────────┐
                    │  Is authenticated? │
                    └─────────┬──────────┘
                              │
                    ┌─────────┴─────────┐
                    │                   │
                   YES                 NO
                    │                   │
                    ▼                   ▼
        ┌─────────────────────┐   ┌────────────┐
        │ Check session_key   │   │   Allow    │
        │  in UserActiveSession│   │  Request   │
        └─────────┬───────────┘   └────────────┘
                  │
        ┌─────────┴─────────┐
        │                   │
    Is Active?          Not Active?
        │                   │
        ▼                   ▼
  ┌──────────┐      ┌──────────────────┐
  │  Allow   │      │ Logout + Message │
  │ Request  │      │ Redirect to Login│
  └──────────┘      └──────────────────┘
```

## Database State Changes

```
BEFORE Second Login:
┌─────────────────────────────────────────────────────────┐
│                UserActiveSession Table                   │
├──────────┬─────────────┬─────────────────┬─────────────┤
│   User   │ Session Key │   IP Address    │  Is Active  │
├──────────┼─────────────┼─────────────────┼─────────────┤
│ student1 │  abc123...  │  192.168.1.100  │    TRUE ✓   │  ← Device A
└──────────┴─────────────┴─────────────────┴─────────────┘


DURING Second Login (invalidate_previous_sessions):
┌─────────────────────────────────────────────────────────┐
│                UserActiveSession Table                   │
├──────────┬─────────────┬─────────────────┬─────────────┤
│   User   │ Session Key │   IP Address    │  Is Active  │
├──────────┼─────────────┼─────────────────┼─────────────┤
│ student1 │  abc123...  │  192.168.1.100  │   FALSE ✗   │  ← Invalidated
└──────────┴─────────────┴─────────────────┴─────────────┘
                                ⬇
           Django Session 'abc123...' DELETED from database


AFTER Second Login (create_user_session):
┌─────────────────────────────────────────────────────────┐
│                UserActiveSession Table                   │
├──────────┬─────────────┬─────────────────┬─────────────┤
│   User   │ Session Key │   IP Address    │  Is Active  │
├──────────┼─────────────┼─────────────────┼─────────────┤
│ student1 │  abc123...  │  192.168.1.100  │   FALSE ✗   │  ← Old (Device A)
│ student1 │  xyz789...  │  192.168.1.200  │    TRUE ✓   │  ← New (Device B)
└──────────┴─────────────┴─────────────────┴─────────────┘
```

## Summary

### Key Points:
1. **Before login** → Invalidate all previous active sessions
2. **During login** → Authenticate and create new session
3. **After login** → Track new session in UserActiveSession
4. **On each request** → Middleware checks if session is still active
5. **If not active** → Auto logout with informative message

### Benefits:
- 🔒 Only ONE active session per user
- 🚀 Automatic enforcement (no manual intervention)
- 📊 Full session tracking in admin panel
- ⚡ Real-time session invalidation
- 💬 Clear user feedback

---
*Flow diagram for Single Sign-On Feature*
