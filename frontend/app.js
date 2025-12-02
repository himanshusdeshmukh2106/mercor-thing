const API_URL = 'http://localhost:8000';
let displayedQuestions = new Set();

async function checkStatus() {
  try {
    const r = await fetch(`${API_URL}/status`);
    const s = await r.json();
    document.getElementById('statusDot').classList.add('connected');
    document.getElementById('statusText').textContent = 'Connected';
    document.getElementById('resumeStatus').textContent = s.resume_loaded ? '✅' : '❌';
    document.getElementById('jobStatus').textContent = s.job_desc_loaded ? '✅' : '❌';
    document.getElementById('questionCount').textContent = s.memory_count;
  } catch (e) {
    document.getElementById('statusDot').classList.remove('connected');
    document.getElementById('statusText').textContent = 'Offline';
  }
}

async function loadMemory() {
  try {
    const r = await fetch(`${API_URL}/memory?t=${Date.now()}`);
    const data = await r.json();
    const convs = data.conversations || [];
    
    convs.forEach(conv => {
      const id = `${conv.timestamp}_${conv.question}`;
      if (!displayedQuestions.has(id)) {
        displayedQuestions.add(id);
        addQuestion(conv);
        console.log('[Frontend] New question:', conv.question.substring(0, 40));
      }
    });
    
    updateHistory(convs);
  } catch (e) {
    console.error('Load error:', e);
  }
}

function addQuestion(data) {
  const container = document.getElementById('currentQuestion');
  const empty = container.querySelector('.empty-state');
  if (empty) container.innerHTML = '';
  
  const card = document.createElement('div');
  card.className = 'question-card';
  
  const time = new Date(data.timestamp * 1000).toLocaleTimeString();
  const keyPointsHtml = data.key_points?.length > 0 
    ? `<div class="key-points"><div class="key-points-title">💡 Key Points</div>${data.key_points.map(p => `<div class="key-point">${p}</div>`).join('')}</div>` 
    : '';
  
  card.innerHTML = `
    <div class="question-header"><span>❓</span><span>Question</span><span class="question-time">${time}</span></div>
    <div class="question-text">${data.question}</div>
    <div class="answer-section">
      <div class="answer-label"><span>🎤</span><span>Answer</span></div>
      <div class="answer-text">${data.suggested_answer}</div>
    </div>
    ${keyPointsHtml}
  `;
  
  container.insertBefore(card, container.firstChild);
}

function updateHistory(convs) {
  const list = document.getElementById('historyList');
  if (!convs.length) {
    list.innerHTML = '<div class="empty-history">No questions yet</div>';
    return;
  }
  list.innerHTML = convs.slice(-10).reverse().map(c => {
    const t = new Date(c.timestamp * 1000).toLocaleTimeString();
    return `<div class="history-item"><div class="history-question">${c.question}</div><div class="history-time">${t}</div></div>`;
  }).join('');
}

async function clearMemory() {
  if (!confirm('Clear history?')) return;
  await fetch(`${API_URL}/memory`, { method: 'DELETE' });
  location.reload();
}

// Start
checkStatus();
loadMemory();
setInterval(loadMemory, 150);
setInterval(checkStatus, 5000);
