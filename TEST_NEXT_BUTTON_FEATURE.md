# Testing the Next Button Feature

## Test Checklist

### ✅ Test 1: Next Button Appears When Configured

**Setup:**
1. Login to Admin panel
2. Go to Question Folders
3. Create/Edit a folder with:
   - Timer enabled: **No** ❌
   - Enable next button: **Yes** ✅
   - Show answer feedback: **Yes** ✅

**Test Steps:**
1. Login as a student
2. Go to Quiz Game
3. Select the configured folder
4. Start the quiz
5. Answer a question

**Expected Result:**
- ✅ No timer appears
- ✅ After answering, feedback shows (correct/incorrect)
- ✅ "Next Question →" button appears below options
- ✅ Button is blue with gradient
- ✅ Question does NOT auto-advance

**Pass Criteria:** Button appears and is clickable

---

### ✅ Test 2: Next Button Advances to Next Question

**Setup:** Same as Test 1

**Test Steps:**
1. Answer a question
2. Wait for button to appear
3. Click "Next Question →" button

**Expected Result:**
- ✅ Current question disappears
- ✅ Next question loads
- ✅ Button disappears
- ✅ Score updates (if answer was correct)

**Pass Criteria:** Smooth transition to next question

---

### ✅ Test 3: Next Button NOT Shown When Timer is Enabled

**Setup:**
1. Edit folder with:
   - Timer enabled: **Yes** ✅
   - Enable next button: **Yes** ✅ (doesn't matter)

**Test Steps:**
1. Start quiz
2. Answer a question

**Expected Result:**
- ✅ Timer shows (15 seconds countdown)
- ✅ No "Next" button appears
- ✅ Auto-advances after answer or timeout
- ✅ Normal timed quiz behavior

**Pass Criteria:** Button never appears when timer is on

---

### ✅ Test 4: Next Button NOT Shown When Disabled

**Setup:**
1. Edit folder with:
   - Timer enabled: **No** ❌
   - Enable next button: **No** ❌

**Test Steps:**
1. Start quiz
2. Answer a question

**Expected Result:**
- ✅ No timer shows
- ✅ No "Next" button appears
- ✅ Auto-advances after short delay (300ms)

**Pass Criteria:** Auto-advance still works without button

---

### ✅ Test 5: Button Works Throughout Entire Quiz

**Setup:** Same as Test 1

**Test Steps:**
1. Answer all 10 questions
2. Click "Next" button after each answer

**Expected Result:**
- ✅ Button appears after every answer
- ✅ All 10 questions completed successfully
- ✅ Quiz ends normally
- ✅ Results screen shows

**Pass Criteria:** Complete quiz without errors

---

### ✅ Test 6: Button Styling and Responsiveness

**Setup:** Same as Test 1

**Test Steps:**
1. Answer a question
2. Hover mouse over button
3. Click button
4. Try on mobile/tablet (if possible)

**Expected Result:**
- ✅ Button has blue gradient
- ✅ Hover effect: lifts slightly
- ✅ Click effect: presses down
- ✅ Smooth animations
- ✅ Works on mobile devices

**Pass Criteria:** Button looks good and feels responsive

---

## Browser Compatibility

Test on:
- [ ] Chrome
- [ ] Firefox
- [ ] Edge
- [ ] Safari
- [ ] Mobile Chrome
- [ ] Mobile Safari

---

## API Testing

### Test API Response

**Request:**
```
GET /api/dino-game/questions/?subject_id=1&folder_id=5
```

**Expected Response:**
```json
{
  "questions": [...],
  "timer_enabled": false,
  "show_answer_feedback": true,
  "enable_next_button": true,
  "count": 10,
  "max_questions": 10
}
```

**Verify:**
- ✅ `enable_next_button` field is present
- ✅ Value matches folder setting

---

## Edge Cases

### Edge Case 1: Rapid Clicking
**Test:** Click button multiple times rapidly

**Expected:** Should only advance once, ignore extra clicks

---

### Edge Case 2: Browser Refresh
**Test:** Refresh page during quiz with button visible

**Expected:** Quiz state restores, button hides on new question

---

### Edge Case 3: Last Question
**Test:** Answer the final question (e.g., 10 of 10)

**Expected:** 
- ✅ Button may appear briefly
- ✅ Quiz ends and shows results
- ✅ No errors

---

## Console Testing

Open browser console (F12) and check for:

1. **Loading Questions:**
   ```
   Timer enabled: false
   Show answer feedback: true
   Enable next button: true
   ```

2. **No Errors:**
   - No red error messages
   - No "undefined" warnings

---

## Admin Panel Testing

### Test Admin Display

1. Go to Admin → Question Folders
2. Check list view

**Expected Columns:**
- Name
- Subject
- Questions count
- Timer Status (⏱️ Enabled or 🔕 Disabled)
- Next Button Status (▶️ Enabled or ⏭️ Disabled)
- Active status
- Created by
- Created date

**Verify:**
- ✅ Icons display correctly
- ✅ Status shows accurate values
- ✅ Can filter by timer and button status

---

## Performance Testing

### Test Quiz Performance

1. Create folder with 50 questions
2. Enable next button
3. Complete quiz

**Monitor:**
- ✅ Button appears within 100ms after answer
- ✅ No lag when clicking
- ✅ Smooth transitions
- ✅ No memory leaks

---

## Regression Testing

Ensure old features still work:

- ✅ Timer mode works normally
- ✅ Auto-advance works when button disabled
- ✅ Answer feedback works
- ✅ Scoring works correctly
- ✅ Quiz completion works
- ✅ Results screen works
- ✅ Review mode works

---

## Common Issues & Solutions

### Issue: Button doesn't appear
**Solution:** 
1. Check folder settings in admin
2. Make sure timer is disabled
3. Clear browser cache
4. Check console for errors

### Issue: Button appears but doesn't work
**Solution:**
1. Check JavaScript console for errors
2. Verify hideNextButton() function exists
3. Refresh page

### Issue: Questions auto-advance despite button
**Solution:**
1. Disable timer in folder settings
2. Verify API response includes `enable_next_button: true`

---

## Test Results Template

```
Date: _____________
Tester: ___________

Test 1: Next Button Appears       [ ] Pass [ ] Fail
Test 2: Button Advances Question   [ ] Pass [ ] Fail  
Test 3: No Button with Timer      [ ] Pass [ ] Fail
Test 4: No Button When Disabled   [ ] Pass [ ] Fail
Test 5: Works Through Quiz        [ ] Pass [ ] Fail
Test 6: Styling/Responsive        [ ] Pass [ ] Fail

API Test:                         [ ] Pass [ ] Fail
Admin Display:                    [ ] Pass [ ] Fail
Performance:                      [ ] Pass [ ] Fail
Regression:                       [ ] Pass [ ] Fail

Notes:
_________________________________
_________________________________
_________________________________

Overall Status: [ ] All Tests Pass [ ] Some Failures
```

---

**Ready for Production:** All tests must pass before deploying to students!
