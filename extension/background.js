// Background service worker
const API_URL = 'http://localhost:8000';

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'RAW_CAPTION') {
    console.log('[Background] Received caption, sending to backend...');
    
    fetch(`${API_URL}/extract-and-answer`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        caption_text: message.captionText,
        code_context: message.codeContext || '',
        url: message.url || ''
      })
    })
    .then(r => r.json())
    .then(result => {
      console.log('[Background] Backend response:', result.questions_found, 'questions');
    })
    .catch(err => {
      console.error('[Background] Error:', err);
    });
  }
  return true;
});

console.log('[Background] Service worker loaded');
