# Quick Start Guide

## ✅ System Status

Both servers are running:
- **Backend API**: http://localhost:8000 (FastAPI + Gemini AI)
- **Frontend UI**: http://localhost:3000 (Web interface)

## 🚀 How to Use

### Step 1: Open the Frontend
Open your browser and go to:
```
http://localhost:3000
```

You should see a beautiful dark UI with "Interview Assistant" header.

### Step 2: Install Chrome Extension

1. Open Chrome and go to: `chrome://extensions/`
2. Enable **Developer mode** (toggle in top-right)
3. Click **Load unpacked**
4. Select the `extension/` folder from this project
5. The extension will install silently (no icon, no popup)

### Step 3: Test It

**Option A: Test with a sample question**

Open a new PowerShell window and run:
```powershell
$body = @{
    question = 'What are your strengths?'
    context = ''
    url = 'test'
} | ConvertTo-Json

Invoke-RestMethod -Uri 'http://localhost:8000/answer' -Method Post -Body $body -ContentType 'application/json'
```

Then refresh http://localhost:3000 to see the answer!

**Option B: Test on a real interview site**

1. Go to any website with captions (e.g., YouTube with captions enabled)
2. The extension will automatically detect questions
3. Check http://localhost:3000 to see AI-generated answers

### Step 4: Customize Your Profile

Edit these files with your actual information:

**Your Resume:**
```
backend/data/resume.txt
```

**Job Description:**
```
backend/data/job_description.txt
```

Then the AI will generate answers tailored to YOUR background!

## 📊 Check Status

Visit http://localhost:8000/status to see:
- Resume loaded: ✅
- Job description loaded: ✅
- API key configured: ✅
- Questions in memory: 1

## 🎯 How It Works

```
Interview Website → Extension (extracts) → Backend API → Gemini AI
                                                            ↓
                                                    Personalized Answer
                                                            ↓
                                                    Frontend Display
```

1. **Extension** runs silently on interview pages
2. **Detects** questions from captions (ends with ? or question words)
3. **Sends** to backend API at localhost:8000
4. **Backend** uses Gemini AI + your resume + job description
5. **Frontend** polls every 2 seconds and displays the answer

## 🔧 Troubleshooting

**Backend not responding?**
```powershell
cd backend
python main.py
```

**Frontend not loading?**
```powershell
cd frontend
python -m http.server 3000
```

**Extension not detecting questions?**
- Check Chrome DevTools Console (F12) for `[Caption Extractor]` logs
- Make sure the page has captions/subtitles enabled

## 🎤 During Interview

1. Keep http://localhost:3000 open in a separate window/monitor
2. When interviewer asks a question (with captions on)
3. Extension detects it automatically
4. Answer appears in frontend within 2-3 seconds
5. Read the suggested answer naturally
6. Optionally save what you actually said for memory

## 📝 Features

- ✅ Silent caption extraction
- ✅ AI-powered personalized answers
- ✅ Key points to remember
- ✅ Conversation memory
- ✅ Save your actual responses
- ✅ Beautiful gradient UI
- ✅ Real-time updates

Enjoy your interview! 🎯
