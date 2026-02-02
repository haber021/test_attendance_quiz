# Quick Reference: Screenshot Protection

## For Instructors

### What Is This?
Screenshot protection prevents students from taking screenshots of exam questions during quizzes and review sessions, reducing the risk of question spreading.

### How It Works
The system automatically:
1. ✅ Activates when a student starts a quiz
2. ✅ Continues during answer review
3. ✅ Verifies protection every 30 seconds
4. ✅ Stops when quiz is completed
5. ✅ Prevents common screenshot methods

### Protection Measures

#### Automatic Protections:
- 🚫 Screenshot keyboard shortcuts blocked (PrintScreen, Ctrl+Shift+S)
- 🚫 Right-click disabled during quiz (mobile)
- 🚫 Text selection disabled (mobile)
- 🚫 Copy/paste blocked
- ✅ Backend verification every 30 seconds

#### What's Logged:
- Student ID
- Quiz session information
- Protection status checks
- Timestamps

### Viewing Logs
1. Access Django admin panel
2. Check application logs for entries containing "Screenshot protection"
3. Look for student ID and session keys

### Testing Protection

#### As an Instructor:
1. Create a test student account
2. Start a quiz as that student
3. Try to take a screenshot
4. Open browser console (F12)
5. Look for messages: "Screenshot protection initialized"

#### Expected Behavior:
- ✅ Cannot screenshot using keyboard shortcuts
- ✅ Cannot copy question text (mobile)
- ✅ Cannot right-click (mobile)
- ✅ Console shows protection messages

### Limitations

**Cannot Prevent:**
- 📱 Physical photos of the screen with another device
- 💻 External screen capture software (some cases)
- 🖥️ Some OS-level screenshot tools

**Recommended Additional Measures:**
1. Use question pools with randomization
2. Set appropriate time limits
3. Enable tab-switch detection (already active)
4. Consider proctoring software for high-stakes exams
5. Regularly update question banks

### Configuration

#### Check if Protection is Active:
1. Student starts quiz
2. Check browser console (F12)
3. Look for: "Screenshot protection initialized"
4. Should see periodic: "Screenshot protection active"

#### Adjust Check Interval:
Edit `dino_game.html` line ~780:
```javascript
}, 30000); // 30 seconds (30000 milliseconds)
```

#### Disable Protection (if needed):
Comment out calls in `dino_game.js`:
```javascript
// Temporarily disable
// if (typeof window.startScreenshotProtection === 'function') {
//     window.startScreenshotProtection(sessionKey, 'quiz');
// }
```

### Troubleshooting

#### Protection Not Starting:
1. Check Django server logs for errors
2. Verify student is logged in correctly
3. Check browser console for JavaScript errors
4. Ensure quiz session is valid

#### False Positives:
1. Check server timezone settings
2. Verify session timeout settings
3. Review Django session configuration

#### Still Able to Screenshot:
1. This is expected for some methods (see Limitations)
2. Combine with other security measures
3. Consider question pool rotation
4. Monitor for unusual answer patterns

### Monitoring Student Activity

#### Already Available:
- ✅ Tab switch violations tracked
- ✅ Quiz attempt counts
- ✅ Time taken per question
- ✅ Answer accuracy

#### View Violations:
1. Log in as instructor
2. Navigate to Quiz Management
3. Check violation reports
4. Review individual student activity

### Best Practices

1. **Inform Students**: Let students know about anti-cheating measures
2. **Test First**: Try the quiz yourself before deploying to students
3. **Monitor Logs**: Regularly check protection logs
4. **Update Questions**: Rotate questions frequently
5. **Combine Measures**: Use multiple security features together

### Quick Actions

#### Enable for All Quizzes:
✅ Already enabled by default

#### View Protection Status:
```bash
# Check Django logs
tail -f logs/django.log | grep "Screenshot protection"
```

#### Emergency Disable:
1. Edit `dino_game.js`
2. Comment out protection calls
3. Restart Django server
4. Clear browser cache

### Support

**For Technical Issues:**
- Check `SCREENSHOT_PROTECTION_FEATURE.md` for detailed documentation
- Review Django application logs
- Test with `test_screenshot_protection.py`

**For Questions:**
- Review existing documentation files
- Check system settings in Django admin
- Test in a sandbox environment first

---

**Feature Status:** ✅ Active
**Last Updated:** February 1, 2026
**Deployed Version:** 1.0
