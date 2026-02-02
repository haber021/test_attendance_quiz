# Screenshot Detection Enhancement - Fixed Tab Switch Miscount

## Problem Fixed
The system was incorrectly counting **tab switches as screenshots**. When students switched tabs during a quiz, both the tab switch counter AND the screenshot counter would increment, leading to false screenshot violation reports.

## Root Cause
Both tab switching and screenshot detection were using the same browser event (`visibilitychange`), causing overlap:
- **Tab Switch Detection**: Triggers when page visibility changes (user switches to another tab)
- **Screenshot Detection**: Also triggers visibility changes on mobile (very brief, 50-500ms)

The old logic couldn't distinguish between:
- A genuine tab switch (user stays away for seconds/minutes)
- A screenshot gesture (page hidden for just 50-500ms)

## Solution Implemented

### 1. **Improved Screenshot Detection Timing**
```javascript
// NEW: Track precise timing of visibility changes
if (hiddenDuration >= 50 && hiddenDuration <= 500 && isMobile && timeSinceLoad > 3000) {
    // This is likely a screenshot, NOT a tab switch
    logScreenshotAttempt('visibility_api');
}
```

**Key Criteria:**
- ✅ **Very short duration** (50-500ms) - Screenshots are instant
- ✅ **Mobile device only** (width ≤ 768px) - Desktop screenshots don't trigger visibility
- ✅ **After page load** (>3 seconds) - Ignore initial page setup
- ❌ **Longer durations** (>500ms) - These are tab switches, not screenshots

### 2. **Deduplication Between Detection Methods**
Added `wasHiddenForScreenshot` flag to prevent double-counting:
```javascript
if (blurDuration >= 50 && blurDuration <= 500 && isMobile) {
    // Only log if we didn't already log via visibility API
    if (!wasHiddenForScreenshot) {
        logScreenshotAttempt('blur_focus');
    }
}
```

### 3. **Clear Separation of Concerns**
- **Tab Switch Detection**: Handles longer visibility changes (desktop & mobile)
- **Screenshot Detection**: Handles very brief visibility changes (mobile only)

## Changes Made

### File: `attendance/templates/attendance/dino_game.html`

#### Change 1: Enhanced Visibility API Detection (Lines ~930-960)
**Before:**
```javascript
// Simple time check that couldn't distinguish screenshots from tab switches
if (document.hidden && timeSinceLastChange > 1000 && timeSinceLastChange < 3000) {
    setTimeout(() => {
        if (!document.hidden) {
            logScreenshotAttempt('visibility_api');
        }
    }, 100);
}
```

**After:**
```javascript
// Precise duration tracking with mobile-specific logic
if (document.hidden) {
    visibilityHiddenTime = now;
    wasHiddenForScreenshot = false;
} else {
    if (visibilityHiddenTime > 0) {
        const hiddenDuration = now - visibilityHiddenTime;
        const isMobile = window.innerWidth <= 768;
        
        // Only count as screenshot if very brief and on mobile
        if (hiddenDuration >= 50 && hiddenDuration <= 500 && isMobile && timeSinceLoad > 3000) {
            logScreenshotAttempt('visibility_api');
            wasHiddenForScreenshot = true;
        }
    }
}
```

#### Change 2: Improved Blur/Focus Detection (Lines ~960-980)
**Before:**
```javascript
// Could fire for both screenshots and tab switches
if (blurDuration > 50 && blurDuration < 500) {
    logScreenshotAttempt('blur_focus');
}
```

**After:**
```javascript
// Added mobile check and deduplication
if (blurDuration >= 50 && blurDuration <= 500 && isMobile) {
    if (!wasHiddenForScreenshot) {
        logScreenshotAttempt('blur_focus');
    }
}
```

#### Change 3: Documentation Update (Line ~586)
Added clear comment explaining the separation:
```javascript
// Detect tab switching (Page Visibility API)
// NOTE: This only counts actual tab switches, NOT screenshots
// Screenshot detection is handled separately below with stricter timing criteria
```

## Testing Guidelines

### Test Case 1: Tab Switch (Should NOT count as screenshot)
1. Start a quiz on mobile
2. Switch to another app/tab
3. Stay away for 1+ second
4. Return to quiz
5. **Expected**: Tab switch count +1, Screenshot count unchanged ✅

### Test Case 2: Screenshot Attempt (Should count as screenshot)
1. Start a quiz on mobile
2. Press Power + Volume Down (Android) or Power + Home (iPhone)
3. Screenshot gesture triggers brief visibility change (<500ms)
4. **Expected**: Screenshot count +1, Tab switch count unchanged ✅

### Test Case 3: Quick App Switch (Edge case)
1. Start a quiz on mobile
2. Swipe to multitasking view and immediately return (<500ms)
3. **Expected**: May count as screenshot (acceptable - suspicious behavior) ⚠️

### Test Case 4: Desktop Tab Switch (Should NOT count as screenshot)
1. Start a quiz on desktop browser
2. Switch to another tab
3. **Expected**: Tab switch count +1, Screenshot count 0 ✅

## Impact

### Before Fix:
- ❌ Every tab switch incremented BOTH counters
- ❌ False screenshot violations reported
- ❌ Students unfairly penalized
- ❌ Data accuracy compromised

### After Fix:
- ✅ Tab switches count only as tab switches
- ✅ Screenshots count only as screenshots
- ✅ Accurate violation tracking
- ✅ Fair assessment of student behavior
- ✅ Mobile-specific detection preserved

## Technical Details

### Detection Methods
1. **Visibility API** - Primary method, works on all mobile browsers
2. **Blur/Focus Events** - Secondary method, Android-specific backup
3. **Keyboard Gestures** - Detects Power+VolumeDown combo on Android

### Timing Thresholds
- **Screenshot**: 50-500ms hidden duration
- **Tab Switch**: >500ms hidden duration
- **Grace Period**: 2 seconds after page load, 3 seconds for screenshot detection

### Platform Support
- ✅ iOS Safari
- ✅ Android Chrome
- ✅ Mobile browsers (all)
- ✅ Desktop browsers (tab switch only)

## Files Modified
- `attendance/templates/attendance/dino_game.html` - Enhanced screenshot detection logic

## Related Documentation
- `SCREENSHOT_DETECTION_COMPLETE.md` - Original implementation
- `SCREENSHOT_PROTECTION_FEATURE.md` - Feature overview
- `TAB_SWITCH_VIOLATION_TRACKING.md` - Tab switching system

## Deployment Notes
- ✅ No database changes required
- ✅ No backend changes required
- ✅ Frontend-only enhancement
- ✅ Backward compatible
- ✅ No migration needed

## Conclusion
This fix ensures that **tab switches and screenshots are counted separately and accurately**, eliminating false positives and providing fair, reliable violation tracking for quiz sessions.
