# ✅ Django Server Setup Checklist

## 🎯 Quick Setup (5 Minutes)

### Before Class Starts:

- [ ] **Step 1: Open Terminal**
  - Press `Win + X`, select "Windows PowerShell" or "Terminal"
  - Navigate to project folder: `cd D:\System-Flow_advance_test`

- [ ] **Step 2: Activate Virtual Environment**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
  ✅ You should see `(.venv)` at the start of your prompt

- [ ] **Step 3: Check Server Configuration**
  ```powershell
  .\show_server_config.ps1
  ```
  ✅ This shows your IP address and all access options

- [ ] **Step 4: Choose Access Method** (Pick ONE based on your scenario)

  **Option A - Classroom (Same WiFi):**
  ```cmd
  run_server_enhanced.bat
  ```
  - Write down the IP address shown (e.g., 192.168.1.100)
  - Tell students to connect to: `http://YOUR_IP:8000`
  
  **Option B - Remote Students:**
  ```powershell
  .\setup_ngrok_tunnel.ps1
  ```
  - Copy the ngrok URL (e.g., https://abc123.ngrok.io)
  - Share this URL with students via chat/email
  
  **Option C - Not Sure? Use Menu:**
  ```cmd
  start_server.bat
  ```
  - Select option based on prompts

- [ ] **Step 5: Verify Server is Running**
  - Open browser
  - Go to: `http://localhost:8000`
  - ✅ You should see the login page

- [ ] **Step 6: Test Student Access**
  - Try accessing from a mobile phone or another device
  - Use the IP/URL you shared with students
  - ✅ Login page should appear

---

## 📱 First-Time Ngrok Setup (One-Time)

Only needed if you plan to use internet tunnels for remote students.

- [ ] **Check if Ngrok is Installed**
  ```powershell
  ngrok version
  ```
  
  **If not installed:**
  - [ ] Download: https://ngrok.com/download
  - [ ] Extract to project folder OR add to PATH
  - [ ] Run configuration: `configure_ngrok.bat`

- [ ] **Optional: Ngrok Authentication** (Recommended)
  - [ ] Sign up: https://dashboard.ngrok.com/signup
  - [ ] Get authtoken from dashboard
  - [ ] Run: `ngrok config add-authtoken YOUR_TOKEN`
  - ✅ Better features and longer sessions

---

## 🎓 Student Instructions Template

### For Classroom (Network Access):
```
📱 HOW TO JOIN THE EXAM:

1. Connect to WiFi: [WIFI_NAME]
2. Open your browser (Chrome, Safari, etc.)
3. Go to: http://[YOUR_IP]:8000
4. Login with your Student ID

Example: http://192.168.1.100:8000
```

### For Remote Students (Tunnel):
```
💻 HOW TO JOIN THE EXAM:

1. Make sure you have internet connection
2. Open your browser
3. Go to: [NGROK_URL]
4. Login with your Student ID

Example: https://abc123.ngrok.io

⚠️ This link is only valid during exam time!
```

---

## 🔍 Pre-Exam Testing Checklist

Do this at least 30 minutes before exam:

- [ ] **Test Server Locally**
  - [ ] Can access via `http://localhost:8000`
  - [ ] Login works
  - [ ] Exam loads correctly

- [ ] **Test from Mobile/Another Device**
  - [ ] Can access via network IP or tunnel URL
  - [ ] Login works
  - [ ] Questions display properly
  - [ ] Can navigate between questions

- [ ] **Test Student Login**
  - [ ] Create test student account if needed
  - [ ] Verify student can login
  - [ ] Check student can see assigned exams

- [ ] **Check System Resources**
  - [ ] Server terminal is running
  - [ ] No error messages in terminal
  - [ ] Laptop is plugged in (not on battery)

- [ ] **Network Stability** (if using network/tunnel)
  - [ ] WiFi is stable
  - [ ] Internet connection is good (for tunnels)
  - [ ] Firewall allows connections

---

## 🚨 During Exam Monitoring

### Keep an Eye On:

- [ ] **Terminal Window**
  - Don't close this window!
  - Watch for errors (they'll appear in red usually)
  - Normal activity shows GET/POST requests

- [ ] **Ngrok Window** (if using tunnel)
  - Don't close this either!
  - Shows active connections
  - Will display if free session is expiring

- [ ] **Student Connection Issues**
  - Keep this checklist handy
  - See troubleshooting section below

### Common Student Questions:

**"I can't connect"**
- [ ] Verify they're on correct WiFi (network access)
- [ ] Check they're using full URL with `http://`
- [ ] Verify server is still running

**"CSRF error"**
- [ ] Have them clear cache and try again
- [ ] Make sure they're using full URL (not just IP)
- [ ] Restart server if needed (already configured to fix this)

**"Page won't load"**
- [ ] Check server terminal for errors
- [ ] Verify they have internet (for tunnel) or WiFi (for network)
- [ ] Try accessing from your device first

---

## 🛑 Stopping the Server

### Normal Shutdown:
- [ ] Press `CTRL + C` in the terminal
- [ ] Wait for "Stopping..." message
- [ ] ✅ Server stopped gracefully

### If Server Won't Stop:
```powershell
# Find the process
netstat -ano | findstr :8000

# Kill it (replace PID with actual number)
taskkill /PID <PID> /F
```

### Cleanup:
- [ ] Close all terminal windows
- [ ] Close ngrok window (if used)
- [ ] Deactivate virtual environment: `deactivate`

---

## 📊 Quick Reference Card (Print This!)

```
┌──────────────────────────────────────────────┐
│         DJANGO SERVER QUICK CARD             │
├──────────────────────────────────────────────┤
│                                              │
│ START SERVER:                                │
│   Classroom: run_server_enhanced.bat         │
│   Remote:    setup_ngrok_tunnel.ps1          │
│   Menu:      start_server.bat                │
│                                              │
│ CHECK STATUS:                                │
│   show_server_config.ps1                     │
│                                              │
│ STOP SERVER:                                 │
│   Press CTRL + C                             │
│                                              │
│ EMERGENCY STOP:                              │
│   netstat -ano | findstr :8000               │
│   taskkill /PID <PID> /F                     │
│                                              │
│ LOCAL TEST:                                  │
│   http://localhost:8000                      │
│                                              │
│ TROUBLESHOOTING:                             │
│   1. Clear browser cache                     │
│   2. Restart server                          │
│   3. Check firewall                          │
│   4. See TUNNEL_ACCESS_GUIDE.md              │
│                                              │
└──────────────────────────────────────────────┘
```

---

## 🔧 Troubleshooting Common Issues

### Issue: Port 8000 already in use

**Solution:**
```powershell
# Find what's using port 8000
netstat -ano | findstr :8000

# Kill the process
taskkill /PID <PID_NUMBER> /F

# Or use a different port
python manage.py runserver 0.0.0.0:8080
```

### Issue: Students getting "Connection Refused"

**Checklist:**
- [ ] Server is actually running (`http://localhost:8000` works)
- [ ] Using correct IP/URL
- [ ] Firewall isn't blocking (temporarily disable to test)
- [ ] Students are on same WiFi (for network access)

### Issue: CSRF Forbidden Error

**Solution:**
- [x] Already fixed in settings.py!
- [ ] Have student clear browser cache
- [ ] Student should use full URL with `http://`
- [ ] Restart server if it was updated recently

### Issue: Ngrok tunnel not working

**Checklist:**
- [ ] Ngrok is installed: `ngrok version`
- [ ] Django server started first
- [ ] Free tier limitations (2-hour sessions)
- [ ] Try re-authenticating: `configure_ngrok.bat`

### Issue: Server is slow/laggy

**Solutions:**
- [ ] Check laptop isn't in power-saving mode
- [ ] Close unnecessary programs
- [ ] Check internet speed (for tunnels)
- [ ] Reduce number of concurrent users if possible

---

## 📞 Emergency Contacts

Before exam day, fill these in:

- **IT Support:** _______________________
- **Network Admin:** _______________________
- **Backup Person:** _______________________

---

## 📝 Post-Exam Tasks

- [ ] Export exam results/data
- [ ] Backup database: `copy db.sqlite3 backup_[DATE].sqlite3`
- [ ] Stop server properly
- [ ] Review any errors in terminal log
- [ ] Document any issues for next time

---

## 🎓 Tips for Smooth Exam Day

1. **Test Everything 1 Day Before**
   - Full run-through with test students
   - Verify all features work
   - Note any issues

2. **Arrive Early on Exam Day**
   - Start server 30 mins before exam
   - Test from multiple devices
   - Have backup plan ready

3. **Have Backup Options**
   - If network access fails, try tunnel
   - If tunnel fails, try different tunnel service
   - Have USB drives with offline backup if needed

4. **Communication**
   - Write connection info on whiteboard
   - Send instructions before exam
   - Have printed copies of student instructions

5. **Stay Calm**
   - Most issues are simple (wrong URL, wrong WiFi)
   - Use this checklist systematically
   - Students follow your lead - stay confident!

---

## ✅ You're Ready!

Print this checklist and keep it handy during exam day. Good luck! 🎉

**Quick Start Command:**
```powershell
.\show_server_config.ps1  # First, check everything
.\start_server.bat        # Then, choose your method
```
