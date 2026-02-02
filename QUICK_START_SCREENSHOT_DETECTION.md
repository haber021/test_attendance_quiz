# Quick Guide: Screenshot Detection on Mobile

## 🎯 What This Does
**Detects and counts** when students take screenshots during quizzes on mobile devices, displaying a real-time counter and logging to the database.

---

## 📱 How to Test

### iOS (iPhone/iPad)
1. Open quiz on mobile browser
2. Take screenshot: **Power + Volume Up**
3. Look for red counter in top-right: 📸 **1**

### Android
1. Open quiz on mobile browser  
2. Take screenshot: **Power + Volume Down**
3. Look for red counter in top-right: 📸 **1**

---

## 🔍 Detection Methods Used

| Method | Platform | How It Works |
|--------|----------|--------------|
| **Visibility API** | iOS & Android | Detects rapid page hide/show |
| **Blur/Focus** | Android | Detects quick window blur |
| **Keyboard Gesture** | Android | Detects Power + Volume keys |
| **Touch Gesture** | iOS | Detects multi-touch patterns |
| **Orientation** | Both | Detects rotation changes |
| **Clipboard** | Both | Detects copy without selection |

---

## 💾 What Gets Saved

**Database Table:** `QuizViolation`

Each screenshot attempt creates/updates a record with:
- **Student** - Who attempted
- **Count** - How many times
- **Session** - Which quiz session
- **Method** - How it was detected
- **Timestamp** - When it occurred

---

## 📊 View Screenshot Counts

### Django Admin
1. Go to Quiz Violations
2. Filter by: `violation_type = screenshot`
3. See all attempts per student

### Django Shell
```python
from attendance.models import QuizViolation

# Get all screenshot violations
violations = QuizViolation.objects.filter(
    violation_type='screenshot'
).order_by('-violation_count')

# Show summary
for v in violations:
    print(f"{v.student.name}: {v.violation_count} attempts")
```

---

## 🎨 What Students See

When screenshot detected:

```
┌────────────────────────────┐
│  📸  Screenshot Attempts   │
│       3                    │
└────────────────────────────┘
```

**Appearance:**
- Top-right corner
- Red gradient background
- Animates in from right
- Pulses on each new attempt
- Stays visible during quiz

---

## 🔧 API Endpoints

### Log Screenshot
```
POST /api/dino-game/log-screenshot/

{
  "session_key": "quiz_123",
  "detection_method": "visibility_api"
}

Response: {"success": true, "violation_count": 1}
```

### Get Count
```
GET /api/dino-game/get-screenshot-count/?session_key=quiz_123

Response: {"success": true, "screenshot_count": 1}
```

---

## 📝 Console Messages

**When quiz starts:**
```
📸 Screenshot detection activated
```

**When screenshot detected:**
```
📸 Screenshot attempt detected: visibility_api Count: 1
```

**When quiz ends:**
```
📸 Screenshot detection deactivated
```

---

## ⚙️ Configuration

### Adjust Sensitivity

**More Sensitive** (catches more, more false positives):
```javascript
// In dino_game.html, change:
if (timeSinceLastChange > 500 && timeSinceLastChange < 2000)
```

**Less Sensitive** (catches less, fewer false positives):
```javascript
// In dino_game.html, change:
if (timeSinceLastChange > 2000 && timeSinceLastChange < 5000)
```

### Disable Specific Methods

Comment out unreliable detection methods:
```javascript
// Disable orientation detection
/*
window.addEventListener('orientationchange', function() {
    // ... detection code ...
});
*/
```

---

## ⚠️ Known Limitations

### Cannot Detect:
- ❌ Physical camera photos of screen
- ❌ External screen recording apps
- ❌ Some third-party screenshot tools
- ❌ Screenshots taken by another device

### May False Positive On:
- ⚠️ Rapid app switching
- ⚠️ Background notifications
- ⚠️ Screen rotation (if enabled)
- ⚠️ Legitimate multi-touch gestures

---

## 🎯 Best Practices

### For Instructors:

1. **Monitor Weekly**
   ```python
   # Check violation summary
   QuizViolation.objects.filter(
       violation_type='screenshot',
       timestamp__gte=timezone.now() - timedelta(days=7)
   ).count()
   ```

2. **Set Thresholds**
   - 1-2 attempts: Warning
   - 3-5 attempts: Investigation
   - 6+ attempts: Academic review

3. **Inform Students**
   - Tell them detection is active
   - Explain consequences
   - Show in syllabus

### For Students:

1. **Counter Visible** - Shows you're being monitored
2. **Stay Focused** - Don't switch apps during quiz
3. **Report Issues** - False detections happen, report them

---

## 🐛 Troubleshooting

### Counter Not Showing
- ✅ Check browser console for errors
- ✅ Verify quiz is active
- ✅ Test with F12 DevTools open

### Too Many Detections
- ✅ Review detection method in logs
- ✅ Disable problematic methods
- ✅ Adjust time thresholds

### Nothing Being Detected
- ✅ Test on real mobile device (not desktop)
- ✅ Check console: "Screenshot detection activated"
- ✅ Verify student is logged in

---

## 📈 Monitoring Dashboard

### Quick Stats Query
```python
from django.db.models import Sum, Count, Avg
from attendance.models import QuizViolation

stats = QuizViolation.objects.filter(
    violation_type='screenshot'
).aggregate(
    total_attempts=Sum('violation_count'),
    total_students=Count('student', distinct=True),
    avg_per_student=Avg('violation_count')
)

print(f"Total attempts: {stats['total_attempts']}")
print(f"Students involved: {stats['total_students']}")
print(f"Average per student: {stats['avg_per_student']:.1f}")
```

### Top Violators
```python
top_violators = QuizViolation.objects.filter(
    violation_type='screenshot'
).values(
    'student__name',
    'student__student_number'
).annotate(
    total=Sum('violation_count')
).order_by('-total')[:10]

for v in top_violators:
    print(f"{v['student__name']}: {v['total']} attempts")
```

---

## 🚀 Quick Start

### 1. Start Testing
```bash
python manage.py runserver
```

### 2. On Mobile
- Log in as student
- Start any quiz
- Try to screenshot

### 3. Check Results
- Look for counter on screen
- Check browser console
- Query database

---

## 📚 Documentation

- **Full Docs:** `SCREENSHOT_DETECTION_COMPLETE.md`
- **Protection:** `SCREENSHOT_PROTECTION_FEATURE.md`
- **Testing:** `test_screenshot_detection.py`

---

## ✅ Status

| Component | Status |
|-----------|--------|
| Detection Active | ✅ Yes |
| Database Logging | ✅ Yes |
| UI Counter | ✅ Yes |
| API Endpoints | ✅ Yes |
| Mobile Support | ✅ Yes |

**Version:** 1.0  
**Last Updated:** February 1, 2026  
**Ready for:** Production Testing

---

## 💡 Quick Tips

1. **Test on real devices** - Desktop won't trigger mobile detections
2. **Monitor logs** - See which methods work best
3. **Adjust sensitivity** - Balance detection vs false positives
4. **Combine security** - Use with tab detection, time limits
5. **Clear communication** - Tell students about monitoring

---

**🎉 System is ready! Test on mobile devices to see it in action.**
