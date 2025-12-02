// Content script - sends raw captions to backend for AI-based question extraction
console.log('[Extension] Content script starting...');

(function() {
  'use strict';
  
  console.log('[Extension] Content script IIFE executing');

  let lastSentText = '';
  let captionSendTimer = null;
  const SEND_DELAY = 1500;
  
  const CAPTION_SELECTORS = [
    '[role="region"][aria-label="Auto captions"] p',
    '[aria-live="polite"][aria-label="Auto captions"] p',
    '[role="region"][aria-live="polite"] p',
    '#caption-text',
    '#caption',
    '.caption-container p'
  ];

  function getCodeContext() {
    const codeBlocks = document.querySelectorAll('pre code');
    if (codeBlocks.length > 0) {
      return Array.from(codeBlocks).map(b => b.textContent).join('\n\n');
    }
    return '';
  }

  function sendToBackend(text) {
    if (text === lastSentText || text.length < 50) return;
    lastSentText = text;
    
    console.log('[Extension] Sending to backend, length:', text.length);
    
    chrome.runtime.sendMessage({
      type: 'RAW_CAPTION',
      captionText: text,
      codeContext: getCodeContext(),
      url: window.location.href,
      timestamp: Date.now()
    }, () => {
      if (chrome.runtime.lastError) {
        console.error('[Extension] Send error:', chrome.runtime.lastError);
      } else {
        console.log('[Extension] Message sent successfully');
      }
    });
  }

  let lastFoundText = '';
  
  function checkCaptions() {
    for (const selector of CAPTION_SELECTORS) {
      const el = document.querySelector(selector);
      if (el) {
        const text = (el.textContent || '').trim();
        if (text.length > 20 && text !== lastFoundText) {
          lastFoundText = text;
          console.log('[Extension] Found caption:', text.substring(0, 50) + '...');
          console.log('[Extension] Setting 1.5s timer before sending...');
          clearTimeout(captionSendTimer);
          captionSendTimer = setTimeout(() => {
            console.log('[Extension] Timer fired, sending to backend...');
            sendToBackend(text);
          }, SEND_DELAY);
          return;
        }
      }
    }
  }

  // Poll for changes
  console.log('[Extension] Setting up polling...');
  setInterval(checkCaptions, 300);
  
  // Also use MutationObserver
  console.log('[Extension] Setting up MutationObserver...');
  new MutationObserver(checkCaptions).observe(document.body, {
    childList: true, subtree: true, characterData: true
  });

  console.log('[Extension] Content script fully loaded and active!');
  console.log('[Extension] Watching for captions with selectors:', CAPTION_SELECTORS);
  
  // Do an immediate check
  checkCaptions();
})();

console.log('[Extension] Content script file executed');
