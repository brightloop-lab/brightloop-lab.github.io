(function () {
  'use strict';

  const config = Object.assign(
    {
      apiUrl: '/api/chat',
      healthUrl: '/api/health',
      title: 'NordicRoast Assistant',
      subtitle: 'Grounded in shop FAQ • Demo by Brightloop Labs',
      welcome:
        'Hi! Ask me anything about NordicRoast shipping, subscriptions, coffee roasts, brewing ratios, or returns.',
      suggestions: [
        'How much is domestic shipping?',
        'How do subscriptions work?',
        'What is your return policy?',
        'Recommended pour-over ratio?',
      ],
    },
    window.BrightloopChatConfig || {}
  );

  const style = document.createElement('style');
  style.textContent = `
    .bl-chat-launcher {
      position: fixed; right: 20px; bottom: 20px; z-index: 9998;
      width: 58px; height: 58px; border-radius: 999px; border: none;
      background: linear-gradient(135deg, #2563EB, #06B6D4);
      color: #fff; cursor: pointer;
      box-shadow: 0 12px 30px rgba(37, 99, 235, 0.35);
      display: grid; place-items: center;
      transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    .bl-chat-launcher:hover { transform: translateY(-2px); box-shadow: 0 16px 34px rgba(37, 99, 235, 0.45); }
    .bl-chat-launcher:focus-visible { outline: 3px solid #06B6D4; outline-offset: 3px; }

    .bl-chat-panel {
      position: fixed; right: 20px; bottom: 90px; z-index: 9999;
      width: min(370px, calc(100vw - 24px));
      height: min(540px, calc(100vh - 120px));
      background: #FFFFFF; color: #0F172A;
      border: 1px solid #E2E8F0; border-radius: 18px;
      box-shadow: 0 24px 60px rgba(15, 23, 42, 0.22);
      display: flex; flex-direction: column; overflow: hidden;
      font-family: Inter, system-ui, -apple-system, sans-serif;
    }
    .bl-chat-panel[hidden] { display: none; }

    .bl-chat-header {
      background: #0F172A; color: #F8FAFC;
      padding: 14px 16px; display: flex; align-items: center; justify-content: space-between; gap: 10px;
    }
    .bl-chat-title { font-weight: 700; font-size: 0.96rem; margin: 0; }
    .bl-chat-sub { font-size: 0.74rem; color: #94A3B8; margin: 2px 0 0; }
    .bl-chat-mode {
      display: inline-block; font-size: 0.68rem; font-weight: 700;
      padding: 2px 8px; border-radius: 999px; margin-left: 6px; vertical-align: middle;
      background: rgba(6, 182, 212, 0.18); color: #67E8F9;
    }
    .bl-chat-mode.live { background: rgba(16, 185, 129, 0.2); color: #6EE7B7; }
    .bl-chat-close {
      background: rgba(255,255,255,0.08); border: none; color: #E2E8F0;
      width: 32px; height: 32px; border-radius: 8px; cursor: pointer; font-size: 1.1rem;
    }
    .bl-chat-close:hover { background: rgba(255,255,255,0.16); }

    .bl-chat-messages {
      flex: 1; overflow-y: auto; padding: 14px; background: #F8FAFC;
      display: flex; flex-direction: column; gap: 10px;
    }
    .bl-msg {
      max-width: 86%; padding: 10px 13px; border-radius: 14px;
      font-size: 0.88rem; line-height: 1.5; white-space: pre-wrap; word-wrap: break-word;
    }
    .bl-msg.bot {
      align-self: flex-start; background: #FFFFFF; color: #0F172A;
      border: 1px solid #E2E8F0; border-bottom-left-radius: 4px;
    }
    .bl-msg.user {
      align-self: flex-end; background: #2563EB; color: #FFFFFF;
      border-bottom-right-radius: 4px;
    }
    .bl-msg.typing { color: #64748B; font-style: italic; }

    .bl-chat-chips {
      display: flex; flex-wrap: wrap; gap: 6px; padding: 8px 12px;
      background: #F8FAFC; border-top: 1px solid #E2E8F0;
    }
    .bl-chip {
      background: #FFFFFF; border: 1px solid #CBD5E1; color: #334155;
      border-radius: 999px; padding: 5px 10px; font-size: 0.75rem; cursor: pointer;
    }
    .bl-chip:hover { border-color: #2563EB; color: #2563EB; }

    .bl-chat-form {
      display: flex; gap: 8px; padding: 10px 12px;
      background: #FFFFFF; border-top: 1px solid #E2E8F0;
    }
    .bl-chat-input {
      flex: 1; border: 1px solid #CBD5E1; border-radius: 10px;
      padding: 10px 12px; font-size: 0.88rem; font-family: inherit; outline: none;
    }
    .bl-chat-input:focus { border-color: #2563EB; box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.14); }
    .bl-chat-send {
      background: #2563EB; color: #FFFFFF; border: none; border-radius: 10px;
      padding: 0 15px; font-weight: 600; font-size: 0.86rem; cursor: pointer;
    }
    .bl-chat-send:hover { background: #1D4ED8; }
    .bl-chat-send:disabled { opacity: 0.6; cursor: not-allowed; }
  `;
  document.head.appendChild(style);

  const launcher = document.createElement('button');
  launcher.type = 'button';
  launcher.className = 'bl-chat-launcher';
  launcher.setAttribute('aria-label', 'Open AI support chat');
  launcher.setAttribute('aria-expanded', 'false');
  launcher.innerHTML =
    '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>';

  const panel = document.createElement('section');
  panel.className = 'bl-chat-panel';
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-label', config.title);
  panel.hidden = true;
  panel.innerHTML = `
    <div class="bl-chat-header">
      <div>
        <h2 class="bl-chat-title">${config.title}<span class="bl-chat-mode" id="bl-mode-badge">...</span></h2>
        <p class="bl-chat-sub">${config.subtitle}</p>
      </div>
      <button type="button" class="bl-chat-close" aria-label="Close chat">&times;</button>
    </div>
    <div class="bl-chat-messages" aria-live="polite"></div>
    <div class="bl-chat-chips"></div>
    <form class="bl-chat-form">
      <input class="bl-chat-input" type="text" placeholder="Ask a question..." maxlength="1000" aria-label="Chat message" required />
      <button class="bl-chat-send" type="submit">Send</button>
    </form>
  `;

  document.body.appendChild(launcher);
  document.body.appendChild(panel);

  const messagesEl = panel.querySelector('.bl-chat-messages');
  const chipsEl = panel.querySelector('.bl-chat-chips');
  const formEl = panel.querySelector('.bl-chat-form');
  const inputEl = panel.querySelector('.bl-chat-input');
  const sendBtn = panel.querySelector('.bl-chat-send');
  const closeBtn = panel.querySelector('.bl-chat-close');
  const modeBadge = panel.querySelector('#bl-mode-badge');

  function appendMessage(text, role) {
    const div = document.createElement('div');
    div.className = `bl-msg ${role}`;
    div.textContent = text;
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return div;
  }

  function updateModeBadge(mode) {
    if (mode === 'gemini') {
      modeBadge.textContent = 'Live Gemini';
      modeBadge.classList.add('live');
    } else {
      modeBadge.textContent = 'Mock Mode';
      modeBadge.classList.remove('live');
    }
  }

  function openPanel() {
    panel.hidden = false;
    launcher.setAttribute('aria-expanded', 'true');
    inputEl.focus();
  }

  function closePanel() {
    panel.hidden = true;
    launcher.setAttribute('aria-expanded', 'false');
    launcher.focus();
  }

  async function sendMessage(text) {
    const clean = text.trim();
    if (!clean) return;

    openPanel();
    appendMessage(clean, 'user');
    inputEl.value = '';
    sendBtn.disabled = true;

    const typingEl = appendMessage('Thinking...', 'bot typing');
    try {
      const res = await fetch(config.apiUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: clean }),
      });
      const data = await res.json();
      typingEl.remove();
      if (!res.ok) {
        appendMessage(data.error || 'Sorry, something went wrong.', 'bot');
      } else {
        if (data.mode) updateModeBadge(data.mode);
        appendMessage(data.reply, 'bot');
      }
    } catch {
      typingEl.remove();
      appendMessage('Unable to reach the local chatbot server. Make sure `node server.js` is running.', 'bot');
    } finally {
      sendBtn.disabled = false;
      inputEl.focus();
    }
  }

  appendMessage(config.welcome, 'bot');

  config.suggestions.forEach((q) => {
    const chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'bl-chip';
    chip.textContent = q;
    chip.addEventListener('click', () => sendMessage(q));
    chipsEl.appendChild(chip);
  });

  launcher.addEventListener('click', () => (panel.hidden ? openPanel() : closePanel()));
  closeBtn.addEventListener('click', closePanel);
  formEl.addEventListener('submit', (e) => {
    e.preventDefault();
    sendMessage(inputEl.value);
  });

  fetch(config.healthUrl)
    .then((r) => r.json())
    .then((d) => {
      if (d && d.mode) updateModeBadge(d.mode);
    })
    .catch(() => updateModeBadge('mock'));

  window.BrightloopChat = { open: openPanel, close: closePanel, send: sendMessage };
})();
