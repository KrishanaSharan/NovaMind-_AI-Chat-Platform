const API_ROOT = 'http://localhost:8000/api';
const API_URL = `${API_ROOT}/chats`;
const AUTH_API_URL = `${API_ROOT}/auth`;
const GUEST_LIMIT = 20;
const token = localStorage.getItem('token');
const isGuest = !token;

let currentChatId = null;
let currentUser = null;
let chatsCache = [];
let guestMessages = JSON.parse(localStorage.getItem('guestMessages') || '[]');
let guestMessagesUsed = Number(
  localStorage.getItem('guestMessagesUsed') ||
  guestMessages.filter((message) => message.role === 'user').length
);

const input = document.getElementById('messageInput');
const sendButton = document.getElementById('sendBtn');
const workspaceOverlay = document.getElementById('workspaceOverlay');
const workspaceTitle = document.getElementById('workspaceTitle');
const workspaceBody = document.getElementById('workspaceBody');
const pdfFileInput = document.getElementById('pdfFileInput');
const toast = document.getElementById('toast');

function authHeaders() {
  return { Authorization: `Bearer ${token}` };
}

async function apiFetch(url, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  let res;
  try {
    res = await fetch(url, { ...options, headers });
  } catch {
    throw new Error('Unable to reach the backend. Restart the FastAPI server and try again.');
  }
  const generationRequest = url.includes('/images/generate');
  if ((res.status === 401 || res.status === 403) && !generationRequest) {
    if (token) {
      localStorage.removeItem('token');
      window.location.replace('login.html');
    }
  }
  return res;
}

function showToast(message, error = false) {
  toast.textContent = message;
  toast.className = `toast show${error ? ' error' : ''}`;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => { toast.className = 'toast'; }, 3200);
}

function escapeHtml(value) {
  const div = document.createElement('div');
  div.textContent = value ?? '';
  return div.innerHTML;
}

async function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text);
    return;
  }
  const temp = document.createElement('textarea');
  temp.value = text;
  temp.style.position = 'fixed';
  temp.style.opacity = '0';
  document.body.appendChild(temp);
  temp.select();
  document.execCommand('copy');
  temp.remove();
}

function formatDate(value) {
  if (!value) return '';
  return new Date(value).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' });
}

function getGuestId() {
  let guestId = localStorage.getItem('guestId');
  if (!guestId) {
    guestId = crypto.randomUUID();
    localStorage.setItem('guestId', guestId);
  }
  return guestId;
}

function getSelectedModel() {
  const [provider, model] = document.getElementById('modelSelect').value.split('|');
  return { provider, model };
}

function getInitials(name, email) {
  const source = (name || email || 'Nova User').trim();
  const parts = source.split(/\s+/).filter(Boolean);
  return (parts.length > 1 ? `${parts[0][0]}${parts.at(-1)[0]}` : source.slice(0, 2)).toUpperCase();
}

function renderUserProfile(user) {
  currentUser = user;
  document.querySelectorAll('[data-user-name]').forEach((element) => { element.textContent = user.name || 'Nova user'; });
  document.querySelectorAll('[data-user-email]').forEach((element) => {
    element.textContent = user.email;
    element.title = user.email;
  });
  document.querySelectorAll('[data-user-initials]').forEach((element) => {
    element.textContent = getInitials(user.name, user.email);
  });
  document.getElementById('userMenu').classList.remove('hidden');
  document.getElementById('sidebarAccount').classList.add('visible');
}

async function loadCurrentUser() {
  if (isGuest) return;
  const res = await apiFetch(`${AUTH_API_URL}/me`);
  if (!res.ok) throw new Error('Unable to load your account.');
  renderUserProfile(await res.json());
}

function logout() {
  fetch(`${AUTH_API_URL}/logout`, { method: 'POST' }).catch(() => {});
  localStorage.removeItem('token');
  localStorage.removeItem('lastChatId');
  window.location.replace('index.html');
}

function renderMessages(messages) {
  const box = document.getElementById('messages');
  box.innerHTML = '';
  if (!messages.length) {
    box.innerHTML = `
      <div class="welcome">
        <div class="welcome-bot">🤖</div>
        <h1>Chat with Nova</h1>
        ${isGuest ? '<p>How can I help you today? You have 20 free messages.</p>' : '<p>How can I help you today?</p>'}
        <div class="suggestions">
          <button class="suggestion" data-prompt="Explain quantum computing in simple terms">Explain quantum computing in simple terms</button>
          <button class="suggestion" data-prompt="Write a Python function to sort a list">Write a Python function to sort a list</button>
          <button class="suggestion" data-prompt="Help me create a marketing plan">Help me create a marketing plan</button>
          <button class="suggestion" data-prompt="Generate ideas for a new app">Generate ideas for a new app</button>
        </div>
      </div>`;
    box.querySelectorAll('.suggestion').forEach((button) => {
      button.addEventListener('click', () => {
        input.value = button.dataset.prompt;
        updateComposer();
        input.focus();
      });
    });
    return;
  }
  const stream = document.createElement('div');
  stream.className = 'message-stream';
  messages.forEach((message) => {
    const row = document.createElement('div');
    row.className = `message-row ${message.role}`;
    const label = message.role === 'assistant'
      ? '<div class="assistant-label"><span class="assistant-dot"></span><span>NovaMind AI</span></div>'
      : '';
    const copyIcon = '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.9"><rect x="9" y="9" width="11" height="11" rx="2"></rect><rect x="4" y="4" width="11" height="11" rx="2"></rect></svg>';
    const editIcon = '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.9"><path d="M12 20h9"></path><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4 12.5-12.5z"></path></svg>';
    const actions = `
      <div class="message-actions">
        <button class="message-action copy-message" type="button" title="Copy" aria-label="Copy message">${copyIcon}</button>
        ${message.role === 'user' ? `<button class="message-action edit-message" type="button" title="Edit" aria-label="Edit prompt">${editIcon}</button>` : ''}
      </div>`;
    row.innerHTML = `<div class="message-stack"><div class="message-bubble">${label}<span class="message-content">${escapeHtml(message.content)}</span></div>${actions}</div>`;
    stream.appendChild(row);
  });
  box.appendChild(stream);
  box.scrollTop = box.scrollHeight;
}

function renderTyping() {
  const box = document.getElementById('messages');
  let stream = box.querySelector('.message-stream');
  if (!stream) {
    box.innerHTML = '';
    stream = document.createElement('div');
    stream.className = 'message-stream';
    box.appendChild(stream);
  }
  const row = document.createElement('div');
  row.id = 'typingMessage';
  row.className = 'message-row assistant';
  row.innerHTML = '<div class="message-bubble"><div class="assistant-label"><span class="assistant-dot"></span><span>NovaMind AI</span></div><span class="typing"><i></i><i></i><i></i></span></div>';
  stream.appendChild(row);
  box.scrollTop = box.scrollHeight;
}

function updateGuestPanel() {
  const panel = document.getElementById('guestPanel');
  if (!isGuest) {
    panel.classList.add('hidden');
    document.getElementById('topGuestActions').classList.add('hidden');
    return;
  }
  const remaining = Math.max(0, GUEST_LIMIT - guestMessagesUsed);
  document.getElementById('guestRemaining').textContent = remaining;
  document.getElementById('guestMeterFill').style.width = `${(remaining / GUEST_LIMIT) * 100}%`;
}

function renderChatList(chats = chatsCache) {
  const list = document.getElementById('chatList');
  list.innerHTML = '';
  chats.forEach((chat) => {
    const item = document.createElement('div');
    item.className = `history-item${chat.id === currentChatId ? ' active' : ''}`;
    item.dataset.chatId = chat.id;
    item.innerHTML = `
      <button title="${escapeHtml(chat.title)}">${escapeHtml(chat.title || 'New Chat')}</button>
      <span class="history-actions">
        <button class="history-icon rename-chat" title="Rename">✎</button>
        <button class="history-icon delete-chat" title="Delete">×</button>
      </span>`;
    item.querySelector(':scope > button').addEventListener('click', () => openChat(chat.id));
    item.querySelector('.rename-chat').addEventListener('click', () => renameChat(chat));
    item.querySelector('.delete-chat').addEventListener('click', () => deleteChat(chat));
    list.appendChild(item);
  });
}

async function fetchChats() {
  const res = await apiFetch(`${API_URL}/`);
  if (!res.ok) throw new Error('Unable to load chat history.');
  chatsCache = await res.json();
  renderChatList();
  return chatsCache;
}

async function loadChats() {
  updateGuestPanel();
  if (isGuest) {
    renderMessages(guestMessages);
    return;
  }
  await loadCurrentUser();
  const chats = await fetchChats();
  if (!chats.length) {
    await createChat();
    return;
  }
  const savedId = Number(localStorage.getItem('lastChatId'));
  const target = chats.find((chat) => chat.id === savedId) || chats[0];
  await openChat(target.id);
}

async function openChat(chatId) {
  currentChatId = chatId;
  localStorage.setItem('lastChatId', String(chatId));
  renderChatList();
  const res = await apiFetch(`${API_URL}/${chatId}/messages`);
  if (!res.ok) {
    showToast('Unable to open this chat.', true);
    return;
  }
  renderMessages(await res.json());
  setSidebar(false);
}

async function createChat() {
  if (isGuest) {
    guestMessages = [];
    localStorage.setItem('guestMessages', '[]');
    renderMessages([]);
    updateGuestPanel();
    return;
  }
  const res = await apiFetch(`${API_URL}/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: 'New Chat' })
  });
  if (!res.ok) {
    showToast('Unable to create a new chat.', true);
    return;
  }
  const chat = await res.json();
  currentChatId = chat.id;
  localStorage.setItem('lastChatId', String(chat.id));
  await fetchChats();
  renderMessages([]);
  input.focus();
  setSidebar(false);
}

async function renameChat(chat) {
  const title = prompt('Rename chat', chat.title || 'New Chat');
  if (!title?.trim()) return;
  const res = await apiFetch(`${API_URL}/${chat.id}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: title.trim().slice(0, 80) })
  });
  if (!res.ok) return showToast('Unable to rename chat.', true);
  await fetchChats();
  showToast('Chat renamed.');
}

async function deleteChat(chat) {
  if (!confirm(`Delete "${chat.title}"? This cannot be undone.`)) return;
  const res = await apiFetch(`${API_URL}/${chat.id}`, { method: 'DELETE' });
  if (!res.ok) return showToast('Unable to delete chat.', true);
  if (currentChatId === chat.id) currentChatId = null;
  const chats = await fetchChats();
  if (chats.length) await openChat(chats[0].id);
  else await createChat();
  showToast('Chat deleted.');
}

async function sendGuestMessage(content) {
  if (guestMessagesUsed >= GUEST_LIMIT) {
    window.location.href = 'login.html?limit=reached';
    return;
  }
  guestMessages.push({ role: 'user', content });
  guestMessagesUsed += 1;
  localStorage.setItem('guestMessagesUsed', String(guestMessagesUsed));
  localStorage.setItem('guestMessages', JSON.stringify(guestMessages));
  renderMessages(guestMessages);
  renderTyping();
  const res = await fetch(`${API_URL}/guest/messages`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Guest-Id': getGuestId() },
    body: JSON.stringify({ content, ...getSelectedModel() })
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || 'Unable to send message.');
  guestMessages.push({ role: 'assistant', content: data.reply });
  localStorage.setItem('guestMessages', JSON.stringify(guestMessages));
  renderMessages(guestMessages);
  updateGuestPanel();
  if (guestMessagesUsed >= GUEST_LIMIT) setTimeout(() => { window.location.href = 'login.html?limit=reached'; }, 1200);
}

async function sendMessage() {
  const content = input.value.trim();
  if (!content) return;
  input.value = '';
  updateComposer();
  input.disabled = true;
  sendButton.disabled = true;
  try {
    if (isGuest) {
      await sendGuestMessage(content);
      return;
    }
    if (!currentChatId) await createChat();
    renderTyping();
    const res = await apiFetch(`${API_URL}/${currentChatId}/messages`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content, ...getSelectedModel() })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || 'Unable to send message.');
    await openChat(currentChatId);
    await fetchChats();
  } catch (error) {
    document.getElementById('typingMessage')?.remove();
    showToast(error.message, true);
  } finally {
    input.disabled = false;
    updateComposer();
    input.focus();
  }
}

function updateComposer() {
  input.style.height = 'auto';
  input.style.height = `${Math.min(input.scrollHeight, 160)}px`;
  sendButton.disabled = !input.value.trim() || input.disabled;
}

function setSidebar(open) {
  document.body.classList.toggle('sidebar-open', open);
}

function requireLogin() {
  if (!isGuest) return true;
  window.location.href = 'login.html';
  return false;
}

function openWorkspace(title, html) {
  workspaceTitle.textContent = title;
  workspaceBody.innerHTML = html;
  workspaceOverlay.classList.add('open');
}

function closeWorkspace() {
  workspaceOverlay.classList.remove('open');
  workspaceBody.innerHTML = '';
}

function openChatSearch() {
  if (isGuest) return showToast('Chat history is available after login.');
  openWorkspace('Search chats', `
    <div class="workspace-form"><input class="workspace-input" id="chatSearchInput" placeholder="Search saved chat titles…" /></div>
    <div class="workspace-list" id="chatSearchResults"></div>`);
  const searchInput = document.getElementById('chatSearchInput');
  const results = document.getElementById('chatSearchResults');
  const render = () => {
    const query = searchInput.value.trim().toLowerCase();
    const matches = chatsCache.filter((chat) => !query || chat.title.toLowerCase().includes(query));
    results.innerHTML = matches.length ? matches.map((chat) => `
      <button class="workspace-row search-result" data-id="${chat.id}">
        <span><strong>${escapeHtml(chat.title)}</strong><span>${formatDate(chat.updated_at || chat.created_at)}</span></span><span>→</span>
      </button>`).join('') : '<div class="workspace-empty">No matching chats.</div>';
    results.querySelectorAll('.search-result').forEach((button) => button.addEventListener('click', async () => {
      closeWorkspace();
      await openChat(Number(button.dataset.id));
    }));
  };
  searchInput.addEventListener('input', render);
  render();
  searchInput.focus();
}

async function openDocuments() {
  if (!requireLogin()) return;
  openWorkspace('Documents', '<div class="workspace-empty">Loading documents…</div>');
  const res = await apiFetch(`${API_ROOT}/pdfs/`);
  if (!res.ok) return showToast('Unable to load documents.', true);
  const files = await res.json();
  workspaceBody.innerHTML = `
    <div class="workspace-form"><button class="workspace-button" id="uploadPdfButton">＋ Upload PDF</button></div>
    <p style="margin:-8px 0 16px;color:#7883a6;font-size:11px">PDF questions use Ollama Mistral locally. Make sure Ollama is running and Mistral is installed.</p>
    <div class="workspace-list" id="documentList">
      ${files.length ? files.map((file) => `
        <div class="workspace-row" data-file-id="${file.id}">
          <span><strong>${escapeHtml(file.filename)}</strong><span>${formatDate(file.created_at)}</span></span>
          <span class="workspace-row-actions"><button class="workspace-button secondary ask-pdf">Ask</button><button class="history-icon delete-pdf">×</button></span>
        </div>`).join('') : '<div class="workspace-empty">No PDFs yet. Upload one to ask questions about it.</div>'}
    </div>`;
  document.getElementById('uploadPdfButton').addEventListener('click', () => pdfFileInput.click());
  workspaceBody.querySelectorAll('.ask-pdf').forEach((button) => button.addEventListener('click', async () => {
    const row = button.closest('[data-file-id]');
    const question = prompt('What would you like to ask about this PDF?');
    if (!question?.trim()) return;
    button.disabled = true;
    const askRes = await apiFetch(`${API_ROOT}/pdfs/${row.dataset.fileId}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, provider: 'ollama', model: 'mistral:latest' })
    });
    const data = await askRes.json();
    button.disabled = false;
    if (!askRes.ok) return showToast(data.detail || 'Unable to read PDF.', true);
    closeWorkspace();
    if (!currentChatId) await createChat();
    input.value = `Question about PDF: ${question}\n\n${data.answer}`;
    updateComposer();
    input.focus();
  }));
  workspaceBody.querySelectorAll('.delete-pdf').forEach((button) => button.addEventListener('click', async () => {
    const row = button.closest('[data-file-id]');
    if (!confirm('Delete this PDF?')) return;
    const deleteRes = await apiFetch(`${API_ROOT}/pdfs/${row.dataset.fileId}`, { method: 'DELETE' });
    if (deleteRes.ok) { showToast('PDF deleted.'); openDocuments(); }
  }));
}

async function openDocuments() {
  if (!requireLogin()) return;
  openWorkspace('Documents', '<div class="workspace-empty">Loading documents...</div>');
  const res = await apiFetch(`${API_ROOT}/pdfs/`);
  if (!res.ok) return showToast('Unable to load documents.', true);
  const files = await res.json();
  workspaceBody.innerHTML = `
    <div class="workspace-form"><button class="workspace-button" id="uploadPdfButton">+ Upload PDF</button></div>
    <p style="margin:-8px 0 16px;color:#7883a6;font-size:11px">PDF questions use Ollama Mistral locally. Make sure Ollama is running and Mistral is installed.</p>
    <div class="workspace-list" id="documentList">
      ${files.length ? files.map((file) => `
        <div class="workspace-row" data-file-id="${file.id}">
          <span><strong>${escapeHtml(file.filename)}</strong><span>${formatDate(file.created_at)}</span></span>
          <span class="workspace-row-actions"><button class="workspace-button secondary ask-pdf">Ask</button><button class="history-icon delete-pdf">x</button></span>
        </div>`).join('') : '<div class="workspace-empty">No PDFs yet. Upload one to ask questions about it.</div>'}
    </div>
    <section class="setting-card" id="pdfQuestionPanel" style="display:none;margin-top:18px">
      <h3 id="pdfQuestionTitle">Ask this PDF</h3>
      <form class="workspace-form" id="pdfQuestionForm">
        <input class="workspace-input" id="pdfQuestionInput" placeholder="Type your question about this PDF..." required />
        <button class="workspace-button" id="pdfQuestionSubmit">Ask</button>
      </form>
      <div id="pdfAnswerBox" style="display:none;margin-top:14px;padding:16px;border:1px solid var(--line);border-radius:12px;background:#0f1738;color:#dfe3f5;white-space:pre-wrap;line-height:1.65"></div>
    </section>`;
  document.getElementById('uploadPdfButton').addEventListener('click', () => pdfFileInput.click());
  let activePdfId = null;
  workspaceBody.querySelectorAll('.ask-pdf').forEach((button) => button.addEventListener('click', () => {
    const row = button.closest('[data-file-id]');
    activePdfId = row.dataset.fileId;
    document.getElementById('pdfQuestionPanel').style.display = 'block';
    document.getElementById('pdfQuestionTitle').textContent = `Ask: ${row.querySelector('strong').textContent}`;
    document.getElementById('pdfAnswerBox').style.display = 'none';
    document.getElementById('pdfAnswerBox').textContent = '';
    document.getElementById('pdfQuestionInput').value = '';
    document.getElementById('pdfQuestionInput').focus();
  }));
  document.getElementById('pdfQuestionForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    const question = document.getElementById('pdfQuestionInput').value.trim();
    if (!question || !activePdfId) return;
    const submit = document.getElementById('pdfQuestionSubmit');
    const answerBox = document.getElementById('pdfAnswerBox');
    submit.disabled = true;
    submit.textContent = 'Reading...';
    answerBox.style.display = 'block';
    answerBox.textContent = 'Ollama Mistral is reading the PDF and preparing an answer...';
    const askRes = await apiFetch(`${API_ROOT}/pdfs/${activePdfId}/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, provider: 'ollama', model: 'mistral:latest' })
    });
    const data = await askRes.json();
    submit.disabled = false;
    submit.textContent = 'Ask';
    if (!askRes.ok) {
      answerBox.textContent = data.detail || 'Unable to read PDF.';
      return showToast(data.detail || 'Unable to read PDF.', true);
    }
    answerBox.textContent = data.answer;
  });
  workspaceBody.querySelectorAll('.delete-pdf').forEach((button) => button.addEventListener('click', async () => {
    const row = button.closest('[data-file-id]');
    if (!confirm('Delete this PDF?')) return;
    const deleteRes = await apiFetch(`${API_ROOT}/pdfs/${row.dataset.fileId}`, { method: 'DELETE' });
    if (deleteRes.ok) { showToast('PDF deleted.'); openDocuments(); }
  }));
}

async function uploadPdf() {
  const file = pdfFileInput.files[0];
  if (!file) return;
  const form = new FormData();
  form.append('file', file);
  showToast('Uploading PDF…');
  const res = await apiFetch(`${API_ROOT}/pdfs/upload`, { method: 'POST', body: form });
  pdfFileInput.value = '';
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    return showToast(data.detail || 'PDF upload failed.', true);
  }
  showToast('PDF uploaded.');
  await openDocuments();
}

async function openImages() {
  if (!requireLogin()) return;
  openWorkspace('Images', '<div class="workspace-empty">Loading images…</div>');
  const res = await apiFetch(`${API_ROOT}/images/history`);
  if (!res.ok) return showToast('Unable to load images.', true);
  const images = await res.json();
  workspaceBody.innerHTML = `
    <form class="workspace-form" id="imageForm"><input class="workspace-input" id="imagePrompt" placeholder="Describe the image you want…" required /><button class="workspace-button">Generate</button></form>
    <div class="image-grid" id="imageGrid">
      ${images.length ? images.map((image) => `
        <article class="image-card" data-image-id="${image.id}">${/\/video\/|video-.*\.svg|\.mp4|\.webm/i.test(image.image_url) ? `<img src="${escapeHtml(image.image_url)}" alt="${escapeHtml(image.prompt)}" loading="lazy" />` : `<img src="${escapeHtml(image.image_url)}" alt="${escapeHtml(image.prompt)}" loading="lazy" />`}
        <footer><p>${escapeHtml(image.prompt)}</p><div class="workspace-row-actions"><a class="workspace-button secondary" href="${escapeHtml(image.image_url)}" target="_blank" rel="noopener">Open</a><button class="history-icon delete-image" type="button">×</button></div></footer></article>`).join('') : '<div class="workspace-empty" style="grid-column:1/-1">No generated images yet.</div>'}
    </div>`;
  document.getElementById('imageForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    const promptText = document.getElementById('imagePrompt').value.trim();
    if (!promptText) return;
    const submit = event.currentTarget.querySelector('button');
    submit.disabled = true;
    submit.textContent = 'Generating…';
    const generateRes = await apiFetch(`${API_ROOT}/images/generate`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: promptText })
    });
    if (!generateRes.ok) {
      const data = await generateRes.json().catch(() => ({}));
      showToast(data.detail || 'Image generation failed.', true);
      submit.disabled = false;
      submit.textContent = 'Generate';
      return;
    }
    showToast('Image generated.');
    openImages();
  });
  workspaceBody.querySelectorAll('.delete-image').forEach((button) => button.addEventListener('click', async () => {
    const card = button.closest('[data-image-id]');
    if (!confirm('Delete this image from history?')) return;
    const deleteRes = await apiFetch(`${API_ROOT}/images/${card.dataset.imageId}`, { method: 'DELETE' });
    if (deleteRes.ok) { showToast('Image removed.'); openImages(); }
  }));
}

async function openImages() {
  if (!requireLogin()) return;
  openWorkspace('Images', '<div class="workspace-empty">Loading media...</div>');
  const res = await apiFetch(`${API_ROOT}/images/history`);
  if (!res.ok) return showToast('Unable to load media history.', true);
  const images = await res.json();
  workspaceBody.innerHTML = `
    <form class="workspace-form" id="imageForm" style="align-items:end">
      <input class="workspace-input" id="imagePrompt" placeholder="Describe what you want to create..." required />
      <select class="workspace-input" id="mediaType" style="max-width:130px">
        <option value="image">Image</option>
        <option value="video">Video</option>
      </select>
      <select class="workspace-input" id="generationModel" style="max-width:170px">
        <option value="svg-roadmap">Perfect text roadmap</option>
        <option value="gemini-2.5-flash-image">Gemini 2.5 Image</option>
        <option value="flux">FLUX</option>
        <option value="gptimage">GPT Image</option>
        <option value="seedream">Seedream (API key)</option>
        <option value="turbo">Fast image</option>
      </select>
      <label class="tool-button" style="height:44px;border:1px solid var(--line);border-radius:10px;padding:0 12px"><input id="enhancePrompt" type="checkbox" checked /> Enhance</label>
      <button class="workspace-button">Generate</button>
    </form>
    <p style="margin:-8px 0 16px;color:#7883a6;font-size:11px">Prompts are refined automatically for stronger composition, lighting, camera, and quality.</p>
    <div class="image-grid" id="imageGrid">
      ${images.length ? images.map((image) => `
        <article class="image-card" data-image-id="${image.id}"><img src="${escapeHtml(image.image_url)}" alt="${escapeHtml(image.prompt)}" loading="lazy" />
        <footer><p>${escapeHtml(image.prompt)}</p><div class="workspace-row-actions"><a class="workspace-button secondary" href="${escapeHtml(image.image_url)}" target="_blank" rel="noopener">Open</a><button class="history-icon delete-image" type="button">x</button></div></footer></article>`).join('') : '<div class="workspace-empty" style="grid-column:1/-1">No generated media yet.</div>'}
    </div>`;
  document.getElementById('mediaType').addEventListener('change', (event) => {
    const model = document.getElementById('generationModel');
    if (event.target.value === 'video') {
      model.innerHTML = '<option value="animated-svg">Animated SVG video</option><option value="seedance">Seedance (API key)</option><option value="veo">Veo alpha (API key)</option>';
    } else {
      model.innerHTML = '<option value="svg-roadmap">Perfect text roadmap</option><option value="gemini-2.5-flash-image">Gemini 2.5 Image</option><option value="flux">FLUX</option><option value="gptimage">GPT Image</option><option value="seedream">Seedream (API key)</option><option value="turbo">Fast image</option>';
    }
  });
  document.getElementById('imageForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    const promptText = document.getElementById('imagePrompt').value.trim();
    if (!promptText) return;
    const submit = event.currentTarget.querySelector('button');
    submit.disabled = true;
    submit.textContent = 'Generating...';
    const generateRes = await apiFetch(`${API_ROOT}/images/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt: promptText,
        media_type: document.getElementById('mediaType').value,
        model: document.getElementById('generationModel').value,
        enhance_prompt: document.getElementById('enhancePrompt').checked
      })
    });
    if (!generateRes.ok) {
      const data = await generateRes.json().catch(() => ({}));
      showToast(data.detail || 'Generation failed.', true);
      submit.disabled = false;
      submit.textContent = 'Generate';
      return;
    }
    const data = await generateRes.json();
    showToast(data.media_type === 'video' ? 'Video generated.' : 'Image generated.');
    openImages();
  });
  workspaceBody.querySelectorAll('.delete-image').forEach((button) => button.addEventListener('click', async () => {
    const card = button.closest('[data-image-id]');
    if (!confirm('Delete this media from history?')) return;
    const deleteRes = await apiFetch(`${API_ROOT}/images/${card.dataset.imageId}`, { method: 'DELETE' });
    if (deleteRes.ok) { showToast('Media removed.'); openImages(); }
  }));
}

function openSettings() {
  if (!requireLogin()) return;
  const twoFactorEnabled = Boolean(currentUser?.two_factor_enabled);
  openWorkspace('Settings', `
    <div class="settings-grid">
      <form class="setting-card" id="profileForm"><h3>Profile</h3>
        <div class="workspace-form"><input class="workspace-input" id="profileName" value="${escapeHtml(currentUser?.name || '')}" placeholder="Your name" /><button class="workspace-button">Save</button></div>
        <span style="color:#7883a6;font-size:11px">${escapeHtml(currentUser?.email || '')}</span>
      </form>
      <div class="setting-card"><h3>Preferred model</h3><p style="color:#7883a6;font-size:12px">Current: ${escapeHtml(document.getElementById('activeModelLabel').textContent)}</p><button class="workspace-button secondary" id="chooseModelButton">Choose model</button></div>
      <div class="setting-card"><h3>Security</h3>
        <div class="security-2fa">
          <div class="workspace-row" style="margin-bottom:12px">
            <span><strong>Two-Factor Authentication</strong><span>${twoFactorEnabled ? 'Enabled with Microsoft Authenticator or any TOTP app.' : 'Add a 6-digit code check after your password.'}</span></span>
            <span style="color:${twoFactorEnabled ? '#86efac' : '#fcd34d'};font-size:11px;font-weight:800">${twoFactorEnabled ? 'ON' : 'OFF'}</span>
          </div>
          <div id="twoFactorSetup" style="display:none">
            <div style="display:grid;grid-template-columns:220px 1fr;gap:18px;align-items:center;margin:12px 0">
              <div>
                <div style="padding:12px;border-radius:14px;background:#fff"><img id="twoFactorQr" alt="2FA QR code" style="width:100%;display:block" /></div>
                <p id="twoFactorSecret" style="margin:10px 0 0;color:#7883a6;font-size:10px;word-break:break-all"></p>
              </div>
              <div>
                <p style="margin:0 0 12px;color:#aeb6d3;font-size:13px">Scan this QR code in Microsoft Authenticator, then enter the 6-digit code it shows.</p>
                <input class="workspace-input" id="twoFactorCode" inputmode="numeric" maxlength="6" placeholder="6-digit code" />
              </div>
            </div>
          </div>
          <div class="workspace-row-actions">
            ${twoFactorEnabled ? '<button class="workspace-button secondary" id="disableTwoFactorButton" type="button" style="border-color:rgba(251,113,133,.45);color:#fecdd3">Disable 2FA</button>' : '<button class="workspace-button" id="startTwoFactorButton" type="button">Enable 2FA</button><button class="workspace-button secondary hidden" id="verifyTwoFactorButton" type="button">Verify</button>'}
          </div>
        </div>
      </div>
      <div class="setting-card"><h3>Account</h3><div class="workspace-row-actions"><button class="workspace-button secondary" id="settingsLogoutButton">Log out</button><button class="workspace-button secondary" id="deleteAccountButton" style="border-color:rgba(251,113,133,.45);color:#fecdd3">Delete account</button></div></div>
    </div>`);
  document.getElementById('profileForm').addEventListener('submit', async (event) => {
    event.preventDefault();
    const name = document.getElementById('profileName').value.trim();
    const res = await apiFetch(`${AUTH_API_URL}/me`, {
      method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name })
    });
    const data = await res.json();
    if (!res.ok) return showToast(data.detail || 'Unable to update profile.', true);
    renderUserProfile(data);
    showToast('Profile updated.');
  });
  document.getElementById('chooseModelButton').addEventListener('click', () => {
    closeWorkspace();
    document.getElementById('modelMenu').classList.add('open');
  });
  document.getElementById('settingsLogoutButton').addEventListener('click', logout);
  document.getElementById('startTwoFactorButton')?.addEventListener('click', async () => {
    try {
      const res = await apiFetch(`${AUTH_API_URL}/2fa/setup`, { method: 'POST' });
      const data = await res.json();
      if (!res.ok) return showToast(data.detail || 'Unable to start 2FA setup.', true);
      document.getElementById('twoFactorQr').src = data.qr_code_url;
      document.getElementById('twoFactorSecret').textContent = `Manual setup key: ${data.secret}`;
      document.getElementById('twoFactorSetup').style.display = 'block';
      document.getElementById('verifyTwoFactorButton').classList.remove('hidden');
      document.getElementById('twoFactorCode').focus();
    } catch (error) {
      showToast(error.message, true);
    }
  });
  document.getElementById('verifyTwoFactorButton')?.addEventListener('click', async () => {
    try {
      const code = document.getElementById('twoFactorCode').value.trim();
      const res = await apiFetch(`${AUTH_API_URL}/2fa/verify`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code })
      });
      const data = await res.json();
      if (!res.ok) return showToast(data.detail || 'Invalid authentication code.', true);
      currentUser.two_factor_enabled = true;
      showToast('Two-factor authentication enabled.');
      openSettings();
    } catch (error) {
      showToast(error.message, true);
    }
  });
  document.getElementById('disableTwoFactorButton')?.addEventListener('click', async () => {
    if (!confirm('Disable two-factor authentication for this account?')) return;
    try {
      const res = await apiFetch(`${AUTH_API_URL}/2fa`, { method: 'DELETE' });
      const data = await res.json();
      if (!res.ok) return showToast(data.detail || 'Unable to disable 2FA.', true);
      currentUser.two_factor_enabled = false;
      showToast('Two-factor authentication disabled.');
      openSettings();
    } catch (error) {
      showToast(error.message, true);
    }
  });
  document.getElementById('deleteAccountButton').addEventListener('click', async () => {
    const confirmed = confirm('Delete your account permanently? This removes your profile, chats, documents, images, and login data. You can register again with the same email after deletion.');
    if (!confirmed) return;
    const res = await apiFetch(`${AUTH_API_URL}/me`, { method: 'DELETE' });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) return showToast(data.detail || 'Unable to delete account.', true);
    localStorage.removeItem('token');
    localStorage.removeItem('lastChatId');
    localStorage.removeItem('guestMessages');
    localStorage.removeItem('guestMessagesUsed');
    showToast('Account deleted.');
    setTimeout(() => { window.location.href = 'signup.html'; }, 700);
  });
}

function startVoiceInput() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) return showToast('Voice input is not supported in this browser.', true);
  const recognition = new Recognition();
  recognition.lang = 'en-US';
  recognition.interimResults = false;
  const button = document.getElementById('voiceBtn');
  button.style.color = '#fff';
  button.textContent = 'Listening…';
  recognition.onresult = (event) => {
    input.value = `${input.value}${input.value ? ' ' : ''}${event.results[0][0].transcript}`;
    updateComposer();
    input.focus();
  };
  recognition.onerror = () => showToast('Voice recognition could not start.', true);
  recognition.onend = () => {
    button.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v4"/></svg><span class="tool-label">Voice</span>';
    button.style.color = '';
  };
  recognition.start();
}

document.getElementById('newChatBtn').addEventListener('click', createChat);
document.getElementById('sendBtn').addEventListener('click', sendMessage);
document.getElementById('homeBtn').addEventListener('click', () => { renderMessages([]); setSidebar(false); });
document.getElementById('searchBtn').addEventListener('click', openChatSearch);
document.getElementById('documentsBtn').addEventListener('click', openDocuments);
document.getElementById('imagesBtn').addEventListener('click', openImages);
document.getElementById('settingsBtn').addEventListener('click', openSettings);
document.getElementById('attachBtn').addEventListener('click', () => { if (requireLogin()) pdfFileInput.click(); });
document.getElementById('voiceBtn').addEventListener('click', startVoiceInput);
pdfFileInput.addEventListener('change', uploadPdf);
document.getElementById('closeWorkspaceBtn').addEventListener('click', closeWorkspace);
workspaceOverlay.addEventListener('click', (event) => { if (event.target === workspaceOverlay) closeWorkspace(); });
document.addEventListener('keydown', (event) => { if (event.key === 'Escape') closeWorkspace(); });

input.addEventListener('input', updateComposer);
input.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    if (input.value.trim()) sendMessage();
  }
});

document.getElementById('messages').addEventListener('click', async (event) => {
  const action = event.target.closest('.message-action');
  if (!action) return;
  const bubble = action.closest('.message-stack')?.querySelector('.message-bubble');
  const text = bubble?.querySelector('.message-content')?.textContent || '';
  if (action.classList.contains('copy-message')) {
    try {
      await copyText(text);
      showToast('Copied.');
    } catch {
      showToast('Copy failed. Select the text and press Ctrl+C.', true);
    }
  }
  if (action.classList.contains('edit-message')) {
    input.value = text;
    updateComposer();
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
    showToast('Prompt loaded for editing.');
  }
});

document.getElementById('openSidebarBtn').addEventListener('click', () => {
  document.body.classList.remove('sidebar-collapsed');
  setSidebar(true);
});
document.getElementById('closeSidebarBtn').addEventListener('click', () => {
  if (window.innerWidth <= 760) setSidebar(false);
  else document.body.classList.add('sidebar-collapsed');
});
document.getElementById('sidebarScrim').addEventListener('click', () => setSidebar(false));

const userMenuButton = document.getElementById('userMenuButton');
const userDropdown = document.getElementById('userDropdown');
userMenuButton.addEventListener('click', (event) => {
  event.stopPropagation();
  userDropdown.classList.toggle('open');
  userMenuButton.setAttribute('aria-expanded', String(userDropdown.classList.contains('open')));
});
document.querySelectorAll('[data-logout-button]').forEach((button) => button.addEventListener('click', logout));
document.getElementById('accountSettingsButton').addEventListener('click', () => {
  userDropdown.classList.remove('open');
  openSettings();
});

const modelSelect = document.getElementById('modelSelect');
const modelMenu = document.getElementById('modelMenu');
const modelPickerButton = document.getElementById('modelPickerBtn');
const activeModelLabel = document.getElementById('activeModelLabel');

function activateModel(provider, model, label) {
  modelSelect.value = `${provider}|${model}`;
  activeModelLabel.textContent = label;
  document.querySelectorAll('.model-option').forEach((option) => {
    const active = option.dataset.provider === provider && option.dataset.model === model;
    option.classList.toggle('active', active);
    option.querySelector('.model-check').textContent = active ? '✓' : '';
  });
  modelMenu.classList.remove('open');
  localStorage.setItem('selectedAIModel', JSON.stringify({ provider, model, label }));
}

modelPickerButton.addEventListener('click', (event) => {
  event.stopPropagation();
  modelMenu.classList.toggle('open');
});
document.querySelectorAll('.model-option').forEach((option) => {
  option.addEventListener('click', () => activateModel(option.dataset.provider, option.dataset.model, option.dataset.label));
});
modelSelect.addEventListener('change', () => {
  const [provider, model] = modelSelect.value.split('|');
  const option = document.querySelector(`.model-option[data-provider="${provider}"][data-model="${model}"]`);
  activateModel(provider, model, option ? option.dataset.label : model);
});
document.addEventListener('click', () => {
  modelMenu.classList.remove('open');
  userDropdown.classList.remove('open');
  userMenuButton.setAttribute('aria-expanded', 'false');
});

try {
  const savedModel = JSON.parse(localStorage.getItem('selectedAIModel'));
  if (savedModel && document.querySelector(`.model-option[data-provider="${savedModel.provider}"][data-model="${savedModel.model}"]`)) {
    activateModel(savedModel.provider, savedModel.model, savedModel.label);
  }
} catch {}

updateComposer();
loadChats().catch((error) => showToast(error.message, true));
