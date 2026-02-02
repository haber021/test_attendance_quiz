# 🚀 Quick Start - Server Access

## ✅ CSRF Error Fixed!

The CSRF verification error has been resolved. The server now supports:
- ✅ Local access (localhost)
- ✅ Network access (same WiFi/LAN)
- ✅ Internet tunnels (ngrok, cloudflare, etc.)

---

## 🎯 Quickest Way to Start

### Option 1: Interactive Menu (Recommended)

**Windows Command Prompt:**
```cmd
start_server.bat
```

**PowerShell:**
```powershell
.\start_server.ps1
```

This menu helps you choose the best method for your needs.

---

## 📖 Access Methods

### 1️⃣ Local Access (Same Computer)
```cmd
python manage.py runserver
```
- Access: `http://localhost:8000`
- Use when: Testing on your own computer

### 2️⃣ Network Access (Classroom WiFi)
```cmd
run_server_enhanced.bat
```
- Access: `http://YOUR_IP:8000` (shown in output)
- Use when: Students in same room/WiFi
- No internet required

### 3️⃣ Internet Tunnel (Remote Students)
```powershell
.\setup_ngrok_tunnel.ps1
```
- Access: `https://xxxx.ngrok.io` (shown in output)
- Use when: Students access from home
- Requires: [Ngrok](https://ngrok.com/download)

---

## 📚 Detailed Guides

- **Full Setup Guide:** [TUNNEL_ACCESS_GUIDE.md](TUNNEL_ACCESS_GUIDE.md)
- **Network Setup:** [NETWORK_SETUP.md](NETWORK_SETUP.md)
- **Server Enhancements:** [SERVER_ENHANCEMENTS.md](SERVER_ENHANCEMENTS.md)

---

## 🔧 First-Time Ngrok Setup

1. **Install Ngrok:**
   - Download: https://ngrok.com/download
   - Or use: `choco install ngrok` (if you have Chocolatey)

2. **Configure (Optional but recommended):**
   ```cmd
   configure_ngrok.bat
   ```
   This adds your authtoken for better features.

3. **Run:**
   ```cmd
   run_with_ngrok.bat
   ```
   Or:
   ```powershell
   .\setup_ngrok_tunnel.ps1
   ```

---

## 🆘 Troubleshooting

### Still Getting CSRF Error?
1. Clear browser cache/cookies
2. Make sure you're using the full URL (with `http://` or `https://`)
3. Restart the Django server
4. Check [TUNNEL_ACCESS_GUIDE.md](TUNNEL_ACCESS_GUIDE.md) for more help

### Ngrok Not Working?
1. Run `configure_ngrok.bat` to check installation
2. Make sure Django server is running first
3. Try the PowerShell version: `.\setup_ngrok_tunnel.ps1`

### Can't Access from Mobile?
1. Make sure both devices are on same WiFi
2. Check firewall settings (allow port 8000)
3. Use `run_server_enhanced.bat` to see the correct IP

---

## 📞 Need Help?

Check the detailed guides or run the interactive menu:
```cmd
start_server.bat
```

---

## ⚡ Created Files

- `run_server_enhanced.bat` - Network access with auto-IP detection
- `run_with_ngrok.bat` - Quick ngrok tunnel setup
- `setup_ngrok_tunnel.ps1` - PowerShell ngrok setup (recommended)
- `configure_ngrok.bat` - First-time ngrok configuration
- `start_server.bat` - Interactive menu (CMD)
- `start_server.ps1` - Interactive menu (PowerShell)
- `TUNNEL_ACCESS_GUIDE.md` - Complete documentation

---

## 💡 Tips

- **Classroom**: Use network access (option 2)
- **Remote class**: Use ngrok tunnel (option 3)
- **Testing**: Use local access (option 1)
- **First time**: Run the interactive menu for guidance
