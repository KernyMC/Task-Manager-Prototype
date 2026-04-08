"""
Task Manager AI — Enhanced Frontend for Hackathon Demo
Features:
- Real-time SSE streaming showing live agent activity
- Agent routing visualization with color-coded chips
- Markdown/emoji response rendering
- New Chat button
- Agent avatar colors per sub-agent
- Google Cloud + ADK branding
"""

import httpx
import uvicorn
import json
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse

app = FastAPI()

ADK_BASE = "http://127.0.0.1:8000"
APP_NAME = "task_manager"
USER_ID  = "demo_user"

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Task Manager AI</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🤖</text></svg>">
<style>
:root {
  --bg:       #030712;
  --surface:  #0f172a;
  --surface2: #1e293b;
  --border:   #1e3a5f;
  --blue:     #3b82f6;
  --purple:   #8b5cf6;
  --green:    #10b981;
  --amber:    #f59e0b;
  --pink:     #ec4899;
  --text:     #f1f5f9;
  --muted:    #64748b;
  --soft:     #94a3b8;
}
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);height:100vh;display:flex;flex-direction:column;overflow:hidden}

/* ── HEADER ── */
header{background:var(--surface2);padding:12px 20px;border-bottom:1px solid var(--border);display:flex;align-items:center;gap:12px;flex-shrink:0;box-shadow:0 1px 20px rgba(0,0,0,0.4)}
.logo{font-size:1.5rem;line-height:1}
header h1{font-size:1.2rem;font-weight:700;color:var(--text);white-space:nowrap}
.badges{display:flex;gap:6px;flex-wrap:wrap}
.badge{font-size:0.65rem;padding:2px 8px;border-radius:10px;font-weight:600;letter-spacing:0.03em}
.badge-blue{background:rgba(59,130,246,0.15);color:#93c5fd;border:1px solid rgba(59,130,246,0.3)}
.badge-purple{background:rgba(139,92,246,0.15);color:#c4b5fd;border:1px solid rgba(139,92,246,0.3)}
.badge-green{background:rgba(16,185,129,0.15);color:#6ee7b7;border:1px solid rgba(16,185,129,0.3)}
.status-dot{width:7px;height:7px;border-radius:50%;background:var(--green);animation:pulse 2s infinite;flex-shrink:0}
.status-txt{font-size:0.75rem;color:var(--muted);white-space:nowrap}
header .right{margin-left:auto;display:flex;align-items:center;gap:8px}

/* ── LAYOUT ── */
.main{display:flex;flex:1;overflow:hidden}

/* ── SIDEBAR ── */
.sidebar{width:230px;background:var(--surface);border-right:1px solid var(--border);display:flex;flex-direction:column;flex-shrink:0}
.sidebar-top{padding:12px}
.new-chat-btn{width:100%;background:linear-gradient(135deg,var(--blue),var(--purple));color:white;border:none;padding:10px;border-radius:8px;cursor:pointer;font-size:0.82rem;font-weight:600;display:flex;align-items:center;justify-content:center;gap:6px;transition:opacity 0.15s;margin-bottom:14px}
.new-chat-btn:hover{opacity:0.85}
.sidebar-scroll{flex:1;overflow-y:auto;padding:0 12px 12px}
.sidebar-scroll::-webkit-scrollbar{width:4px}
.sidebar-scroll::-webkit-scrollbar-thumb{background:var(--border);border-radius:2px}
.sec-title{font-size:0.65rem;text-transform:uppercase;letter-spacing:0.1em;color:var(--muted);margin:14px 0 6px;font-weight:700}
.qbtn{width:100%;text-align:left;background:transparent;border:1px solid transparent;color:var(--soft);padding:8px 10px;border-radius:7px;cursor:pointer;margin-bottom:3px;font-size:0.8rem;transition:all 0.12s;display:flex;align-items:center;gap:8px;line-height:1.3}
.qbtn:hover{background:rgba(59,130,246,0.08);border-color:rgba(59,130,246,0.25);color:var(--text)}
.qbtn .qi{font-size:0.95rem;flex-shrink:0;width:18px;text-align:center}
.sidebar-footer{padding:12px;border-top:1px solid var(--border);font-size:0.68rem;color:var(--muted);line-height:1.6}
.sidebar-footer span{display:block}

/* ── CHAT ── */
.chat-area{flex:1;display:flex;flex-direction:column;overflow:hidden;background:var(--bg)}
.messages{flex:1;overflow-y:auto;padding:20px 24px;display:flex;flex-direction:column;gap:12px}
.messages::-webkit-scrollbar{width:5px}
.messages::-webkit-scrollbar-track{background:transparent}
.messages::-webkit-scrollbar-thumb{background:var(--border);border-radius:3px}

/* ── MESSAGES ── */
.msg{display:flex;gap:10px;animation:fadeUp 0.2s ease;max-width:84%}
.msg.user{align-self:flex-end;flex-direction:row-reverse}
.msg.assistant{align-self:flex-start}
@keyframes fadeUp{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}

.av{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:0.9rem;flex-shrink:0;margin-top:3px;font-weight:700;color:white}
.av-user{background:var(--blue)}
.av-personal_assistant{background:var(--blue)}
.av-tasks_agent{background:var(--green)}
.av-calendar_agent{background:var(--amber)}
.av-notes_agent{background:var(--purple)}
.av-workflow_agent{background:var(--pink)}

.bubble-wrap{display:flex;flex-direction:column;gap:4px;min-width:0}
.bubble{padding:10px 14px;border-radius:12px;font-size:0.855rem;line-height:1.7;word-break:break-word}
.msg.user .bubble{background:var(--blue);color:white;border-bottom-right-radius:3px}
.msg.assistant .bubble{background:var(--surface2);color:var(--text);border:1px solid var(--border);border-bottom-left-radius:3px}
.msg-meta{font-size:0.68rem;color:var(--muted);display:flex;align-items:center;gap:5px}
.msg.user .msg-meta{justify-content:flex-end}
.agent-tag{font-size:0.62rem;padding:1px 6px;border-radius:8px;font-weight:600}
.tag-personal_assistant{background:rgba(59,130,246,0.15);color:#93c5fd}
.tag-tasks_agent{background:rgba(16,185,129,0.15);color:#6ee7b7}
.tag-calendar_agent{background:rgba(245,158,11,0.15);color:#fcd34d}
.tag-notes_agent{background:rgba(139,92,246,0.15);color:#c4b5fd}
.tag-workflow_agent{background:rgba(236,72,153,0.15);color:#f9a8d4}

/* ── ACTIVITY STREAM ── */
.activity{align-self:flex-start;max-width:84%;animation:fadeUp 0.2s ease}
.activity-inner{display:flex;flex-direction:column;gap:5px;padding:8px 12px;background:rgba(30,42,59,0.6);border:1px solid var(--border);border-radius:10px;border-bottom-left-radius:3px}
.activity-chip{display:flex;align-items:center;gap:7px;font-size:0.78rem;color:var(--soft)}
.chip-dot{width:6px;height:6px;border-radius:50%;flex-shrink:0;animation:chipPulse 1s infinite}
@keyframes chipPulse{0%,100%{opacity:1}50%{opacity:0.3}}
.chip-blue{background:var(--blue)}
.chip-green{background:var(--green)}
.chip-amber{background:var(--amber)}
.chip-purple{background:var(--purple)}
.chip-pink{background:var(--pink)}

/* ── INPUT ── */
.input-wrap{padding:14px 20px;background:var(--surface2);border-top:1px solid var(--border);display:flex;gap:10px;align-items:flex-end;flex-shrink:0}
#input{flex:1;background:var(--surface);border:1px solid var(--border);color:var(--text);padding:11px 15px;border-radius:10px;font-size:0.875rem;outline:none;resize:none;height:44px;max-height:120px;transition:border 0.15s;font-family:inherit;line-height:1.5}
#input:focus{border-color:var(--blue)}
#input::placeholder{color:var(--muted)}
.send-btn{background:var(--blue);color:white;border:none;padding:11px 18px;border-radius:10px;cursor:pointer;font-size:0.875rem;font-weight:600;transition:all 0.15s;white-space:nowrap;height:44px;display:flex;align-items:center;gap:6px}
.send-btn:hover{background:#2563eb;transform:translateY(-1px)}
.send-btn:disabled{background:var(--border);color:var(--muted);cursor:not-allowed;transform:none}
.input-hint{font-size:0.7rem;color:var(--muted);padding:0 20px 8px;text-align:center}

/* ── WELCOME ── */
.welcome-bubble ul{padding-left:4px;list-style:none}
.welcome-bubble li{padding:2px 0;display:flex;align-items:center;gap:6px}
.agent-pill{display:inline-flex;align-items:center;gap:4px;padding:1px 7px;border-radius:8px;font-size:0.78rem;font-weight:600}

/* ── RESPONSE FORMATTING ── */
.bubble .resp-line{display:block;padding:1px 0}
.bubble .resp-header{font-weight:700;color:#e2e8f0;margin-top:6px;margin-bottom:2px}
.bubble strong{color:#e2e8f0}
.bubble code{background:var(--bg);padding:1px 5px;border-radius:4px;font-size:0.82em;color:#93c5fd}

@keyframes pulse{0%,100%{opacity:1}50%{opacity:0.4}}
</style>
</head>
<body>

<header>
  <div class="logo">🤖</div>
  <h1>Task Manager AI</h1>
  <div class="badges">
    <span class="badge badge-blue">Google ADK</span>
    <span class="badge badge-purple">Gemini 2.5 Flash</span>
    <span class="badge badge-green">AlloyDB AI</span>
  </div>
  <div class="right">
    <div class="status-dot"></div>
    <span class="status-txt">Live</span>
  </div>
</header>

<div class="main">

  <!-- SIDEBAR -->
  <div class="sidebar">
    <div class="sidebar-top">
      <button class="new-chat-btn" onclick="newChat()">✦ New Conversation</button>
    </div>
    <div class="sidebar-scroll">

      <div class="sec-title">⚡ Workflows</div>
      <button class="qbtn" onclick="fillInput('What do I have today?')"><span class="qi">🌅</span>Daily Standup</button>
      <button class="qbtn" onclick="fillInput('Plan my week')"><span class="qi">🗓️</span>Plan My Week</button>
      <button class="qbtn" onclick="fillInput('Give me a summary of everything')"><span class="qi">📊</span>Executive Summary</button>
      <button class="qbtn" onclick="fillInput('Prepare me for the Architecture review meeting')"><span class="qi">📋</span>Meeting Prep</button>

      <div class="sec-title">✅ Tasks</div>
      <button class="qbtn" onclick="fillInput('List all my pending tasks ordered by due date')"><span class="qi">⏳</span>Pending Tasks</button>
      <button class="qbtn" onclick="fillInput('Show my high priority tasks')"><span class="qi">🔴</span>High Priority</button>
      <button class="qbtn" onclick="fillInput('Show overdue tasks')"><span class="qi">⚠️</span>Overdue</button>
      <button class="qbtn" onclick="fillInput('Show a task count summary grouped by status')"><span class="qi">📈</span>Task Summary</button>

      <div class="sec-title">📅 Calendar</div>
      <button class="qbtn" onclick="fillInput('What events do I have today?')"><span class="qi">📌</span>Today's Events</button>
      <button class="qbtn" onclick="fillInput('Show my agenda for this week')"><span class="qi">📆</span>Week Agenda</button>
      <button class="qbtn" onclick="fillInput('Do I have any scheduling conflicts this week?')"><span class="qi">⚡</span>Check Conflicts</button>

      <div class="sec-title">📝 Notes</div>
      <button class="qbtn" onclick="fillInput('Show all my notes')"><span class="qi">📒</span>All Notes</button>
      <button class="qbtn" onclick="fillInput('Find notes similar to ADK multi-agent setup')"><span class="qi">🔍</span>Semantic: ADK</button>
      <button class="qbtn" onclick="fillInput('Find notes about vector search and embeddings')"><span class="qi">🔍</span>Semantic: Vectors</button>

    </div>
    <div class="sidebar-footer">
      <span>🏗️ 4 specialized agents</span>
      <span>🗄️ AlloyDB + pgvector</span>
      <span>⚡ Vertex AI · us-central1</span>
    </div>
  </div>

  <!-- CHAT -->
  <div class="chat-area">
    <div class="messages" id="messages">
      <div class="msg assistant">
        <div class="av av-personal_assistant">🤖</div>
        <div class="bubble-wrap">
          <div class="bubble welcome-bubble">
            <strong>👋 Welcome to Task Manager AI</strong><br><br>
            I'm a <strong>multi-agent system</strong> built with Google ADK, coordinating 4 specialized agents over AlloyDB:<br><br>
            <ul>
              <li><span class="agent-pill tag-tasks_agent">✅ tasks_agent</span> — create, update, filter tasks</li>
              <li><span class="agent-pill tag-calendar_agent">📅 calendar_agent</span> — events, agenda, conflicts</li>
              <li><span class="agent-pill tag-notes_agent">📝 notes_agent</span> — notes + pgvector semantic search</li>
              <li><span class="agent-pill tag-workflow_agent">⚙️ workflow_agent</span> — multi-step orchestration</li>
            </ul>
            <br>Use the quick actions on the left or ask me anything!
          </div>
          <div class="msg-meta">
            <span class="agent-tag tag-personal_assistant">personal_assistant</span>
            <span>just now</span>
          </div>
        </div>
      </div>
    </div>

    <div class="input-wrap">
      <textarea id="input" placeholder="Ask about your tasks, events, or notes... (Enter to send)" onkeydown="handleKey(event)" rows="1" oninput="autoResize(this)"></textarea>
      <button class="send-btn" id="sendBtn" onclick="sendMessage()">
        <span>Send</span><span>↑</span>
      </button>
    </div>
    <div class="input-hint">Powered by Google ADK · AlloyDB AI · Gemini 2.5 Flash</div>
  </div>

</div>

<script>
// ── CONFIG ──────────────────────────────────────────────────
const AGENT_ICONS = {
  personal_assistant: '🤖',
  tasks_agent:        '✅',
  calendar_agent:     '📅',
  notes_agent:        '📝',
  workflow_agent:     '⚙️'
};
const AGENT_CHIP_COLOR = {
  personal_assistant: 'chip-blue',
  tasks_agent:        'chip-green',
  calendar_agent:     'chip-amber',
  notes_agent:        'chip-purple',
  workflow_agent:     'chip-pink'
};

let sessionId = null;
let isBusy    = false;

// ── SESSION ──────────────────────────────────────────────────
async function initSession() {
  try {
    const r = await fetch('/api/session', {method:'POST', headers:{'Content-Type':'application/json'}, body:'{}'});
    const d = await r.json();
    sessionId = d.id;
  } catch(e) {
    appendMsg('⚠️ Could not connect to the ADK server on port 8000. Make sure it is running.', 'assistant', 'personal_assistant');
  }
}

async function newChat() {
  document.getElementById('messages').innerHTML = '';
  sessionId = null;
  await initSession();
  appendMsg('New conversation started. How can I help you?', 'assistant', 'personal_assistant');
}

// ── SEND MESSAGE ─────────────────────────────────────────────
async function sendMessage(text) {
  if (isBusy) return;
  const input = document.getElementById('input');
  const msg   = text || input.value.trim();
  if (!msg || !sessionId) return;

  input.value = '';
  autoResize(input);
  isBusy = true;
  document.getElementById('sendBtn').disabled = true;

  appendMsg(msg, 'user', null);

  // Activity container
  const actEl = createActivityEl();
  scrollDown();

  let finalText  = '';
  let finalAgent = 'personal_assistant';

  try {
    const resp = await fetch('/api/stream', {
      method:  'POST',
      headers: {'Content-Type': 'application/json'},
      body:    JSON.stringify({session_id: sessionId, message: msg})
    });

    const reader  = resp.body.getReader();
    const decoder = new TextDecoder();
    let   buffer  = '';

    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, {stream: true});

      // Split on double newline (SSE event boundary)
      const parts = buffer.split('\n\n');
      buffer = parts.pop();

      for (const part of parts) {
        const line = part.trim();
        if (!line.startsWith('data:')) continue;
        try {
          const ev      = JSON.parse(line.slice(5).trim());
          const author  = ev.author  || 'personal_assistant';
          const actions = ev.actions || {};
          const cParts  = ev.content?.parts || [];

          // Routing
          if (actions.transferToAgent) {
            addChip(actEl, `Routing to ${actions.transferToAgent}`, AGENT_CHIP_COLOR[actions.transferToAgent] || 'chip-blue');
          }

          for (const p of cParts) {
            if (p.functionCall) {
              const fname = p.functionCall.name;
              if (fname === 'query_database')   addChip(actEl, `${author}: querying AlloyDB…`, AGENT_CHIP_COLOR[author] || 'chip-blue');
              if (fname === 'execute_database') addChip(actEl, `${author}: writing to AlloyDB…`, AGENT_CHIP_COLOR[author] || 'chip-blue');
            }
            if (p.text && p.text.trim()) {
              finalText  = p.text;
              finalAgent = author;
            }
          }
          scrollDown();
        } catch(_) {}
      }
    }
  } catch(e) {
    finalText  = '⚠️ Error: ' + e.message;
    finalAgent = 'personal_assistant';
  }

  // Remove activity, show response
  actEl.remove();
  if (finalText) appendMsg(finalText, 'assistant', finalAgent);

  isBusy = false;
  document.getElementById('sendBtn').disabled = false;
  scrollDown();
}

// ── ACTIVITY ELEMENT ─────────────────────────────────────────
function createActivityEl() {
  const msgs = document.getElementById('messages');
  const wrap = document.createElement('div');
  wrap.className = 'activity';
  wrap.innerHTML = `<div class="activity-inner" id="act-inner">
    <div class="activity-chip"><span class="chip-dot chip-blue"></span>Thinking…</div>
  </div>`;
  msgs.appendChild(wrap);
  return wrap;
}

function addChip(actEl, text, colorClass) {
  const inner = actEl.querySelector('.activity-inner');
  if (!inner) return;
  const chip = document.createElement('div');
  chip.className = 'activity-chip';
  chip.innerHTML = `<span class="chip-dot ${colorClass}"></span>${escHtml(text)}`;
  inner.appendChild(chip);
}

// ── APPEND MESSAGE ───────────────────────────────────────────
function appendMsg(text, role, agentName) {
  const msgs = document.getElementById('messages');
  const div  = document.createElement('div');
  div.className = `msg ${role}`;

  const icon  = agentName ? (AGENT_ICONS[agentName] || '🤖') : '👤';
  const avCls = role === 'user' ? 'av-user' : `av-${agentName || 'personal_assistant'}`;
  const tag   = agentName ? `<span class="agent-tag tag-${agentName}">${agentName}</span>` : '';
  const time  = new Date().toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'});

  const formatted = formatResponse(text);

  if (role === 'user') {
    div.innerHTML = `
      <div class="av av-user">👤</div>
      <div class="bubble-wrap">
        <div class="bubble">${escHtml(text)}</div>
        <div class="msg-meta">${time}</div>
      </div>`;
  } else {
    div.innerHTML = `
      <div class="av ${avCls}">${icon}</div>
      <div class="bubble-wrap">
        <div class="bubble">${formatted}</div>
        <div class="msg-meta">${tag}<span>${time}</span></div>
      </div>`;
  }
  msgs.appendChild(div);
  scrollDown();
}

// ── FORMAT RESPONSE ──────────────────────────────────────────
function formatResponse(text) {
  let html = escHtml(text);

  // Bold: **text**
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  // Inline code
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
  // Newlines → breaks with line class
  const lines = html.split(/\n/);
  let out = '';
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) { out += '<br>'; continue; }
    // Bullet detection
    if (/^[-•·]\s/.test(trimmed)) {
      out += `<span class="resp-line">　${trimmed}</span>`;
    } else if (/^#{1,3}\s/.test(trimmed)) {
      out += `<span class="resp-header">${trimmed.replace(/^#+\s/,'')}</span>`;
    } else {
      out += `<span class="resp-line">${line}</span>`;
    }
  }
  return out;
}

function escHtml(t) {
  return t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

// ── UTILS ────────────────────────────────────────────────────
function scrollDown() {
  const msgs = document.getElementById('messages');
  requestAnimationFrame(() => { msgs.scrollTop = msgs.scrollHeight; });
}

function fillInput(text) {
  const input = document.getElementById('input');
  input.value = text;
  autoResize(input);
  input.focus();
}

function autoResize(el) {
  el.style.height = '44px';
  el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}

function handleKey(e) {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
}

initSession();
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTML


@app.post("/api/session")
async def create_session():
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(
            f"{ADK_BASE}/apps/{APP_NAME}/users/{USER_ID}/sessions",
            json={}
        )
        return r.json()


@app.post("/api/stream")
async def stream_chat(request: Request):
    body       = await request.json()
    session_id = body["session_id"]
    message    = body["message"]

    async def event_generator():
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream("POST", f"{ADK_BASE}/run_sse", json={
                "app_name":    APP_NAME,
                "user_id":     USER_ID,
                "session_id":  session_id,
                "new_message": {"role": "user", "parts": [{"text": message}]}
            }) as response:
                async for line in response.aiter_lines():
                    if line.strip():
                        yield line + "\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
