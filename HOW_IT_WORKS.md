# How The Extension Scrapes Captions

## Overview

The extension uses a **Content Script** that runs inside the webpage and reads the DOM (Document Object Model) - the HTML structure of the page.

## 🔍 Step-by-Step Process

### 1. **Content Script Injection**

When you visit any webpage, Chrome automatically injects `content.js` into the page because of this in `manifest.json`:

```json
"content_scripts": [{
  "matches": ["<all_urls>"],
  "js": ["content.js"],
  "run_at": "document_idle"
}]
```

- `<all_urls>` = runs on every website
- `document_idle` = waits until page is loaded

### 2. **Finding Caption Elements**

The script searches for HTML elements that typically contain captions using **CSS selectors**:

```javascript
const CAPTION_SELECTORS = [
  '[class*="caption"]',      // Any element with "caption" in class name
  '[class*="subtitle"]',     // Any element with "subtitle" in class name
  '[class*="cc"]',           // Closed captions
  '[aria-live="polite"]',    // Accessibility live regions
  '[role="status"]',         // Status announcements
  '.ytp-caption-segment',    // YouTube specific
  '[class*="transcript"]'    // Transcript elements
];
```

**Example HTML it finds:**
```html
<div class="caption-text">What are your strengths?</div>
<span class="ytp-caption-segment">Tell me about yourself</span>
<div aria-live="polite">Why do you want this job?</div>
```

### 3. **Two Scanning Methods**

#### A. **Initial Scan** (when page loads)
```javascript
function scanExistingCaptions() {
  CAPTION_SELECTORS.forEach(selector => {
    const elements = document.querySelectorAll(selector);
    elements.forEach(el => {
      const text = extractText(el);
      if (text) processCaptionText(text);
    });
  });
}
```

This finds captions already on the page.

#### B. **Live Monitoring** (for dynamic captions)
```javascript
const observer = new MutationObserver((mutations) => {
  // Watches for new elements being added to the page
});

observer.observe(document.body, {
  childList: true,    // Watch for new child elements
  subtree: true,      // Watch entire tree
  characterData: true // Watch for text changes
});
```

**MutationObserver** is like a security camera that watches the webpage for changes:
- When new caption appears → it detects it
- When caption text changes → it detects it
- Works for live/streaming captions

### 4. **Extracting Text**

```javascript
function extractText(element) {
  const text = (element.innerText || element.textContent || '').trim();
  return text.length > 0 ? text : null;
}
```

- `innerText` = visible text (what you see)
- `textContent` = all text including hidden
- `.trim()` = removes extra spaces

### 5. **Detecting Questions**

```javascript
function isQuestion(text) {
  const trimmed = text.trim();
  
  // Method 1: Ends with question mark
  if (trimmed.endsWith('?')) return true;
  
  // Method 2: Starts with question words
  const questionWords = /^(what|when|where|who|why|how|is|are|can|could|would|should|do|does|did|tell me|describe|explain)/i;
  return questionWords.test(trimmed) && trimmed.length > 15;
}
```

**Examples:**
- ✅ "What are your strengths?" → Detected (ends with ?)
- ✅ "Tell me about yourself" → Detected (starts with "tell me")
- ✅ "Can you describe your experience?" → Detected (both)
- ❌ "I am a software engineer" → Not detected (statement)

### 6. **Building Context**

```javascript
const captionBuffer = [];

function processCaptionText(text) {
  captionBuffer.push(text);  // Add to buffer
  
  if (captionBuffer.length > BUFFER_MAX_SIZE) {
    captionBuffer.shift();  // Remove oldest
  }
  
  if (isQuestion(text)) {
    const context = captionBuffer.slice(0, -1).join(' ');
    sendQuestionToBackground(text, context);
  }
}
```

**Example:**
```
Buffer: ["Hello", "Welcome to the interview", "Let's start", "What are your strengths?"]
                                                                      ↑
                                                                  Question!
Context: "Hello Welcome to the interview Let's start"
Question: "What are your strengths?"
```

### 7. **Sending to Backend**

```javascript
function sendQuestionToBackground(question, context) {
  chrome.runtime.sendMessage({
    type: 'QUESTION_DETECTED',
    question: question,
    context: context,
    url: window.location.href,
    timestamp: Date.now()
  });
}
```

This sends a message to `background.js` which then calls the FastAPI backend.

## 🎯 Real-World Example

### YouTube with Captions

1. **Page loads** → Content script injected
2. **Initial scan** → Finds existing caption elements
3. **User plays video** → Captions appear dynamically
4. **MutationObserver detects** → New `<span class="ytp-caption-segment">` added
5. **Extract text** → "What are your strengths?"
6. **Check if question** → Yes! (ends with ?)
7. **Send to backend** → API generates answer
8. **Frontend displays** → You see what to say

### Interview Platform (e.g., HireVue)

1. **Interviewer speaks** → Platform shows live transcript
2. **HTML updates** → `<div class="transcript-text">Tell me about yourself</div>`
3. **MutationObserver catches it** → New element detected
4. **Extract & analyze** → "Tell me about yourself" (starts with "tell me")
5. **Send to backend** → AI generates personalized answer
6. **You read answer** → Respond naturally

## 🔒 Why Extension is Needed

**Q: Can't we just scrape from outside the browser?**

**A: No, because of CORS (Cross-Origin Resource Security)**

```
External Script → ❌ BLOCKED by browser security
                     (Can't access other websites' DOM)

Chrome Extension → ✅ ALLOWED
                      (Runs inside the page context)
```

Extensions have special permissions to:
- Read page content (DOM)
- Monitor changes (MutationObserver)
- Access all websites (`<all_urls>`)

## 📊 Data Flow

```
┌─────────────────────────────────────────────┐
│  Interview Website (e.g., YouTube)          │
│  <div class="caption">What are your         │
│  strengths?</div>                           │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│  Content Script (content.js)                │
│  - Finds caption elements                   │
│  - Extracts text                            │
│  - Detects questions                        │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│  Background Script (background.js)          │
│  - Receives question                        │
│  - Sends to API                             │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│  Backend API (localhost:8000)               │
│  - Receives question                        │
│  - Reads resume + job description           │
│  - Calls Gemini AI                          │
│  - Returns personalized answer              │
└────────────────┬────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────┐
│  Frontend (localhost:3000)                  │
│  - Polls backend every 2 seconds            │
│  - Displays answer                          │
│  - Shows key points                         │
└─────────────────────────────────────────────┘
```

## 🛠️ Customizing Caption Selectors

If the extension doesn't detect captions on your interview platform, you can add custom selectors:

1. Open the interview page
2. Press F12 (DevTools)
3. Click the "Select Element" tool
4. Click on a caption
5. Look at the HTML - find the class name
6. Add it to `CAPTION_SELECTORS` in `extension/content.js`

**Example:**
```javascript
const CAPTION_SELECTORS = [
  // ... existing selectors
  '.your-platform-caption-class',  // Add your custom selector
  '#interview-transcript'
];
```

## 🔍 Debugging

To see what the extension is doing:

1. Open interview page
2. Press F12 (DevTools)
3. Go to Console tab
4. Look for messages: `[Interview Assistant] Content script loaded`
5. When question detected: `[Caption Extractor] Question detected: ...`

This shows you exactly what text is being extracted and sent to the backend!
