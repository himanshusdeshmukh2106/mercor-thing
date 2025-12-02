# Interview Assistant

AI-powered interview coach that extracts questions from interview websites and generates personalized answers based on your resume.

## Architecture

```
┌─────────────────┐      ┌──────────────┐      ┌─────────────┐
│  Interview Site │ ───> │  Extension   │ ───> │   Backend   │
│  (with captions)│      │  (extracts)  │      │  (FastAPI)  │
└─────────────────┘      └──────────────┘      └──────┬──────┘
                                                       │
                                                       ▼
                                              ┌────────────────┐
                                              │  Gemini 2.0    │
                                              │  Flash AI      │
                                              └────────┬───────┘
                                                       │
                                                       ▼
                                              ┌────────────────┐
                                              │  Web Frontend  │
                                              │  (shows answer)│
                                              └────────────────┘
```

## Quick Start

### 1. Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

Add your Gemini API key to `backend/.env`:
```
GEMINI_API_KEY=your-key-here
```

Start the server:
```bash
python main.py
```

### 2. Add Your Documents

Edit these files:
- `backend/data/resume.txt` - Your CV/Resume
- `backend/data/job_description.txt` - Job posting

### 3. Install Extension

1. Open Chrome: `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select `extension/` folder

The extension runs silently (no icon, no popup).

### 4. Open Frontend

Open `frontend/index.html` in your browser or run:
```bash
cd frontend
python -m http.server 3000
```
Then visit: `http://localhost:3000`

### 5. Start Interview

1. Go to interview website with captions
2. Extension automatically extracts questions
3. Frontend shows what you should say in real-time

## Features

✅ Silent caption extraction (no UI in extension)
✅ Separate web frontend for answers
✅ Gemini 2.0 Flash AI
✅ Conversation memory
✅ Key points for each answer
✅ Save your actual responses
✅ Beautiful gradient UI

## How It Works

1. **Extension** monitors interview page for captions
2. **Detects** questions (ends with ? or question keywords)
3. **Sends** to FastAPI backend
4. **Backend** uses Gemini AI + your resume + job description
5. **Frontend** polls backend and displays answer
6. **You** read the answer and respond naturally

## Why Extension?

Websites block external apps from reading their content (CORS security). The extension runs inside the webpage, so it can access the DOM and extract captions.
