# 🌐 Multi-Access Server Setup Guide

## Fixed CSRF Error ✅

**Problem:** "Origin checking failed - http://localhost:8000 does not match any trusted origins"

**Solution:** Added `CSRF_TRUSTED_ORIGINS` to `core/settings.py` with:
- Local addresses (localhost, 127.0.0.1)
- Network IP addresses (auto-detected)
- Support for environment variable configuration for tunnels

---

## 🚀 Server Access Methods

### 1. Local Access (Same Computer)
```bash
run_server_optimized.bat
```
Access at: `http://localhost:8000`

### 2. Network Access (Same WiFi/LAN)
```bash
run_server_enhanced.bat
```
- Automatically detects your local IP
- Students on same WiFi can access via `http://YOUR_IP:8000`
- Perfect for classroom setting

### 3. Tunnel Access (Remote Students via Internet)

#### Option A: Ngrok (Recommended) ⭐

**Quick Start:**
```bash
# Windows (Batch)
run_with_ngrok.bat

# PowerShell (Recommended)
powershell -ExecutionPolicy Bypass -File setup_ngrok_tunnel.ps1
```

**Manual Setup:**
1. **Install Ngrok:**
   - Download: https://ngrok.com/download
   - Or with Chocolatey: `choco install ngrok`
   
2. **Sign up (Optional but recommended):**
   - Free account: https://dashboard.ngrok.com/signup
   - Adds authtoken for better features
   - Command: `ngrok config add-authtoken YOUR_TOKEN`

3. **Start Tunnel:**
   ```bash
   # Terminal 1: Start Django
   python manage.py runserver 0.0.0.0:8000
   
   # Terminal 2: Start Ngrok
   ngrok http 8000
   ```

4. **Share URL:**
   - Copy the `https://xxxx.ngrok.io` URL from ngrok
   - Share with students
   - They access your server via this URL

**Ngrok Features:**
- ✅ HTTPS (secure)
- ✅ Free tier available
- ✅ Shows request logs
- ✅ Can inspect HTTP traffic
- ⚠️ URL changes on restart (unless paid plan)
- ⚠️ Free sessions expire after 2 hours

#### Option B: Cloudflare Tunnel

**Setup:**
1. **Install:**
   ```bash
   # Download from:
   https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/install-and-setup/installation/
   ```

2. **Run:**
   ```bash
   # Terminal 1: Start Django
   python manage.py runserver 0.0.0.0:8000
   
   # Terminal 2: Start Tunnel
   cloudflared tunnel --url http://localhost:8000
   ```

**Features:**
- ✅ Free and unlimited
- ✅ Fast and reliable
- ✅ No account required for quick tunnels
- ⚠️ URL changes on restart

#### Option C: LocalTunnel

**Setup:**
1. **Install (requires Node.js):**
   ```bash
   npm install -g localtunnel
   ```

2. **Run:**
   ```bash
   # Terminal 1: Start Django
   python manage.py runserver 0.0.0.0:8000
   
   # Terminal 2: Start Tunnel
   lt --port 8000 --subdomain myexam
   ```

**Features:**
- ✅ Simple and lightweight
- ✅ Can request custom subdomain
- ⚠️ Less reliable than ngrok/cloudflare
- ⚠️ May have captcha for first-time visitors

---

## 🔧 Environment Variable Configuration

For production or advanced setups, you can set environment variables:

### Additional Hosts (for ALLOWED_HOSTS)
```bash
# Windows CMD
set ADDITIONAL_HOSTS=example.com,subdomain.example.com

# PowerShell
$env:ADDITIONAL_HOSTS="example.com,subdomain.example.com"

# Linux/Mac
export ADDITIONAL_HOSTS="example.com,subdomain.example.com"
```

### CSRF Trusted Origins (for tunnels)
```bash
# Windows CMD
set CSRF_TRUSTED_ORIGINS=https://myapp.ngrok.io,https://myapp.cloudflare.com

# PowerShell
$env:CSRF_TRUSTED_ORIGINS="https://myapp.ngrok.io,https://myapp.cloudflare.com"

# Linux/Mac
export CSRF_TRUSTED_ORIGINS="https://myapp.ngrok.io,https://myapp.cloudflare.com"
```

Then start the server normally.

---

## 📱 Student Access Instructions

### For Local Network (Classroom)
1. Connect to the same WiFi as the teacher's computer
2. Get the IP address from teacher (e.g., `192.168.1.100`)
3. Open browser and go to: `http://192.168.1.100:8000`

### For Remote Access (Tunnel)
1. Get the tunnel URL from teacher (e.g., `https://abc123.ngrok.io`)
2. Open browser and navigate to that URL
3. Login normally - works exactly like local access

---

## 🛠️ Troubleshooting

### CSRF Error Still Appearing
1. Clear browser cache and cookies
2. Make sure you're using the full URL (including `http://` or `https://`)
3. Verify the origin is in `CSRF_TRUSTED_ORIGINS` in settings.py
4. Restart the Django server after changing settings

### Ngrok Tunnel Not Working
1. Check if ngrok is in PATH: `ngrok version`
2. Verify Django server is running: `http://localhost:8000`
3. Check ngrok account limits (free tier has restrictions)
4. Try authenticating: `ngrok config add-authtoken YOUR_TOKEN`

### Students Can't Connect via Network IP
1. Check firewall settings (allow port 8000)
2. Verify both are on same WiFi network
3. Try disabling Windows Firewall temporarily to test
4. Use `ipconfig` to verify correct IP address

### Connection Refused
1. Make sure server is running on `0.0.0.0:8000` (not `127.0.0.1`)
2. Check if another process is using port 8000
3. Try a different port: `python manage.py runserver 0.0.0.0:8080`

---

## 🎯 Recommended Setup by Scenario

### Classroom (All in Same Room)
- **Use:** Network access via local IP
- **Script:** `run_server_enhanced.bat`
- **Why:** Fast, reliable, no internet required

### Hybrid (Some Remote Students)
- **Use:** Ngrok tunnel
- **Script:** `setup_ngrok_tunnel.ps1`
- **Why:** HTTPS, inspector, reliable

### Fully Remote Class
- **Use:** Cloudflare Tunnel or Ngrok
- **Why:** Free, reliable, HTTPS

### Quick Demo/Testing
- **Use:** LocalTunnel
- **Why:** Fastest setup

---

## 📊 Comparison Table

| Method | Setup Difficulty | Speed | Reliability | Cost | HTTPS | URL Stability |
|--------|------------------|-------|-------------|------|-------|---------------|
| Local Network | Easy | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Free | ❌ | ⭐⭐⭐⭐⭐ |
| Ngrok | Easy | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Free/Paid | ✅ | ⭐⭐⭐ |
| Cloudflare | Medium | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | Free | ✅ | ⭐⭐⭐ |
| LocalTunnel | Easy | ⭐⭐⭐ | ⭐⭐⭐ | Free | ✅ | ⭐⭐ |

---

## 🔐 Security Notes

1. **Development Mode:** Current setup is for development (DEBUG=True)
2. **Production:** Before deploying to production:
   - Set `DEBUG = False`
   - Remove `'*'` from `ALLOWED_HOSTS`
   - Use environment variables for secrets
   - Enable HTTPS
   - Set `SESSION_COOKIE_SECURE = True`
3. **Tunnels:** Free tunnel URLs are temporary - don't hardcode them
4. **Firewall:** Keep Windows Firewall enabled in production

---

## 📝 Quick Reference Commands

```bash
# Start local development server
python manage.py runserver 0.0.0.0:8000

# Start with enhanced info
run_server_enhanced.bat

# Start with Ngrok (PowerShell)
.\setup_ngrok_tunnel.ps1

# Start with Ngrok (Batch)
run_with_ngrok.bat

# Check IP address
ipconfig

# Test if server is running
curl http://localhost:8000

# Kill process on port 8000 (if stuck)
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```
