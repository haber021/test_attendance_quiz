# Screenshot Protection - System Flow Diagram

## Overall Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        STUDENT BROWSER                          │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │              Quiz/Review Interface                       │  │
│  │  (dino_game.html + dino_game.js)                        │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              │ User Starts Quiz/Review          │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │      Screenshot Protection (JavaScript)                  │  │
│  │                                                          │  │
│  │  • Generate unique session key                          │  │
│  │  • Start periodic verification (every 30s)              │  │
│  │  • Block keyboard shortcuts                             │  │
│  │  • Disable text selection (mobile)                      │  │
│  │  • Prevent right-click (mobile)                         │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              │ POST request every 30s           │
│                              ▼                                  │
└─────────────────────────────────────────────────────────────────┘
                               │
                               │ HTTPS/HTTP
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      DJANGO BACKEND                             │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │   URL Router (urls.py)                                   │  │
│  │   /api/dino-game/screenshot-protection/                 │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │   Endpoint: dino_game_screenshot_protection()           │  │
│  │                                                          │  │
│  │   1. Verify student authentication                      │  │
│  │   2. Validate session exists                            │  │
│  │   3. Check mode (quiz/review)                           │  │
│  │   4. Log protection check                               │  │
│  │   5. Return status JSON                                 │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │            Django Session Store                          │  │
│  │                                                          │  │
│  │   • quiz_session_{session_key}                          │  │
│  │   • quiz_review_{session_key}                           │  │
│  └─────────────────────────────────────────────────────────┘  │
│                              │                                  │
│                              ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │              Application Logs                            │  │
│  │                                                          │  │
│  │   INFO: Screenshot protection check                     │  │
│  │         Student: 2021-12345                             │  │
│  │         Session: quiz_123456789_abc                     │  │
│  │         Mode: quiz                                      │  │
│  └─────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Quiz Flow Sequence

```
STUDENT                    BROWSER                   BACKEND
  │                          │                          │
  │ Click "Start Quiz"       │                          │
  │─────────────────────────>│                          │
  │                          │                          │
  │                          │ Generate session_key     │
  │                          │ (quiz_1738396800000_abc) │
  │                          │                          │
  │                          │ startScreenshotProtection│
  │                          │ (sessionKey, 'quiz')     │
  │                          │                          │
  │                          │ POST /screenshot-protect │
  │                          │─────────────────────────>│
  │                          │                          │
  │                          │                Authenticate
  │                          │                Validate session
  │                          │                Log check
  │                          │                          │
  │                          │  {success: true,         │
  │                          │   protection_active: true}
  │                          │<─────────────────────────│
  │                          │                          │
  │  Display Question        │                          │
  │<─────────────────────────│                          │
  │                          │                          │
  │  (30 seconds pass)       │                          │
  │                          │                          │
  │                          │ POST /screenshot-protect │
  │                          │─────────────────────────>│
  │                          │  {success: true}         │
  │                          │<─────────────────────────│
  │                          │                          │
  │  (repeats every 30s)     │                          │
  │                          │                          │
  │  Answer questions        │                          │
  │─────────────────────────>│                          │
  │                          │                          │
  │                          │ Continue protection      │
  │                          │                          │
  │  Click "Submit"          │                          │
  │─────────────────────────>│                          │
  │                          │                          │
  │                          │ stopScreenshotProtection │
  │                          │                          │
  │  View Results            │                          │
  │<─────────────────────────│                          │
```

## Review Flow Sequence

```
STUDENT                    BROWSER                   BACKEND
  │                          │                          │
  │ Enter Review Mode        │                          │
  │─────────────────────────>│                          │
  │                          │                          │
  │                          │ Generate new session_key │
  │                          │ (review_1738396850000_xyz)│
  │                          │                          │
  │                          │ startScreenshotProtection│
  │                          │ (sessionKey, 'review')   │
  │                          │                          │
  │                          │ POST /screenshot-protect │
  │                          │─────────────────────────>│
  │                          │  {mode: 'review',        │
  │                          │   protection_active: true}
  │                          │<─────────────────────────│
  │                          │                          │
  │  Review Answers          │                          │
  │<─────────────────────────│                          │
  │                          │                          │
  │  Change answers          │                          │
  │─────────────────────────>│                          │
  │                          │                          │
  │  (Protection continues)  │                          │
  │                          │                          │
  │  Click "Submit Final"    │                          │
  │─────────────────────────>│                          │
  │                          │                          │
  │                          │ stopScreenshotProtection │
  │                          │                          │
  │  View Results            │                          │
  │<─────────────────────────│                          │
```

## Protection Layers

```
┌────────────────────────────────────────────────────────┐
│               DEFENSE IN DEPTH                         │
└────────────────────────────────────────────────────────┘

Layer 1: Browser-Level Prevention
┌────────────────────────────────────────────────────────┐
│  • Block PrintScreen key                               │
│  • Block Ctrl+Shift+S                                  │
│  • Disable text selection (mobile)                     │
│  • Prevent right-click (mobile)                        │
│  • Meta tag: screenshot="disabled"                     │
└────────────────────────────────────────────────────────┘
                        ↓
Layer 2: Session Validation
┌────────────────────────────────────────────────────────┐
│  • Unique session keys per quiz/review                 │
│  • Server-side session storage                         │
│  • Periodic validation (30s)                           │
│  • Mode tracking (quiz/review)                         │
└────────────────────────────────────────────────────────┘
                        ↓
Layer 3: Activity Logging
┌────────────────────────────────────────────────────────┐
│  • Log all protection checks                           │
│  • Track student ID and session                        │
│  • Timestamp all activities                            │
│  • Mode and status tracking                            │
└────────────────────────────────────────────────────────┘
                        ↓
Layer 4: Behavioral Detection
┌────────────────────────────────────────────────────────┐
│  • Tab switch detection (existing)                     │
│  • Violation counting (existing)                       │
│  • Time tracking per question                          │
│  • Answer pattern analysis                             │
└────────────────────────────────────────────────────────┘
```

## State Machine

```
┌─────────────┐
│   IDLE      │
│ (No Quiz)   │
└──────┬──────┘
       │
       │ Student starts quiz
       │
       ▼
┌─────────────────────────┐
│   QUIZ MODE             │
│                         │
│  • Protection ON        │
│  • Session: quiz_*      │
│  • Verify every 30s     │
│  • Block screenshots    │
└──────┬──────────────────┘
       │
       │ Timer expires OR
       │ Student clicks Review
       │
       ▼
┌─────────────────────────┐
│   REVIEW MODE           │
│                         │
│  • Protection ON        │
│  • Session: review_*    │
│  • Verify every 30s     │
│  • Allow answer changes │
└──────┬──────────────────┘
       │
       │ Student submits answers
       │
       ▼
┌─────────────┐
│  RESULTS    │
│             │
│  • Protection OFF       │
│  • Display score        │
│  • Show feedback        │
└──────┬──────┘
       │
       │ Student clicks "Back to Lobby"
       │
       ▼
┌─────────────┐
│   IDLE      │
└─────────────┘
```

## Data Flow

```
Frontend                    Backend                   Storage
────────                    ───────                   ───────

Session Key                                          
quiz_123_abc    ──────>    Validation  ──────>      Session Store
                           │                         quiz_session_*
                           │
                           ▼
                          Check Mode
                           │
                           ▼
                          Verify Auth
                           │
                           ▼
                          Log Check  ──────>        Application Logs
                           │                         INFO: Screenshot...
                           │
                           ▼
                          Return JSON ──────>       Response Cache
                          {success: true}
```

## Integration Points

```
┌─────────────────────────────────────────────────────────┐
│                  EXISTING SYSTEM                        │
│                                                         │
│  ┌──────────────┐      ┌──────────────┐               │
│  │ Quiz System  │      │ Violation    │               │
│  │              │      │ Tracking     │               │
│  └──────┬───────┘      └──────┬───────┘               │
│         │                     │                        │
│         │                     │                        │
│         ▼                     ▼                        │
│  ┌─────────────────────────────────────┐              │
│  │   Screenshot Protection (NEW)       │              │
│  │                                     │              │
│  │   • Works with existing systems    │              │
│  │   • No conflicts                   │              │
│  │   • Complementary security         │              │
│  └─────────────────────────────────────┘              │
│         │                     │                        │
│         ▼                     ▼                        │
│  ┌──────────────┐      ┌──────────────┐               │
│  │ Session      │      │ Logging      │               │
│  │ Management   │      │ System       │               │
│  └──────────────┘      └──────────────┘               │
└─────────────────────────────────────────────────────────┘
```

## Component Interaction

```
dino_game.html          dino_game.js           views.py
──────────────          ────────────           ────────

startScreenshotProtection()
      │                       │                    │
      │  Called from  ────────┼──>  startGame()   │
      │                       │                    │
      │                       │  Calls             │
      │<──────────────────────┘                    │
      │                                            │
      │  Makes POST request                        │
      │────────────────────────────────────────────┼──>
      │                                            │
      │                                    Validates session
      │                                    Logs check
      │                                    Returns status
      │                                            │
      │<───────────────────────────────────────────┘
      │                                            
      │  (30 seconds later)                        
      │                                            
      │  Repeat...                                 
```

---

**Visual Guide Version:** 1.0  
**Last Updated:** February 1, 2026  

This diagram should help understand how all components work together!
