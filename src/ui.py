import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import korpus
from ask import jalankan

HOST = "127.0.0.1"
PORT = 8501

HTML_PAGE = """
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Minecraft Village Trading League RAG Assistant</title>

<style>
@font-face {
  font-family: "Minecraft";
  src: url("/fonts/Minecraft.ttf") format("truetype");
}

:root {
  --bg: #10151b;
  --black: #101010;
  --panel: #252525;
  --panel-light: #383838;
  --stone: #555555;
  --border: #777777;
  --green: #65b84a;
  --green-dark: #386b32;
  --yellow: #f6cf55;
  --white: #f5f5f5;
  --muted: #b5b5b5;
  --red: #d65a4a;
}

* {
  box-sizing: border-box;
  font-family: "Minecraft", monospace;
}

body {
  margin: 0;
  height: 100vh;
  color: var(--white);
  background:
    linear-gradient(rgba(0,0,0,.65), rgba(0,0,0,.82)),
    url("/images/minecraft_dark_background.jpg") center / cover fixed;
  display: flex;
  overflow: hidden;
}

button, input, select {
  font: inherit;
}

.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  height: 100vh;
  padding: 15px;
  gap: 12px;
}

/* HEADER */

header {
  background: rgba(0,0,0,.88);
  border: 3px solid var(--stone);
  box-shadow: inset 0 0 0 2px #252525, 0 5px 0 rgba(0,0,0,.5);
  padding: 13px 18px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 13px;
}

.brand-icon {
  width: 42px;
  height: 42px;
  background: #386b32;
  border: 3px solid #85c76b;
  display: grid;
  place-items: center;
  font-size: 23px;
  box-shadow: inset -4px -4px rgba(0,0,0,.25);
}

.brand-icon img {
  width: 24px;
  height: 24px;
  object-fit: contain;
  image-rendering: pixelated;
}

.brand h1 {
  font-size: 15px;
  color: var(--yellow);
  margin: 0;
  text-shadow: 2px 2px #000;
}

.brand p {
  color: var(--muted);
  font-size: 12px;
  margin: 7px 0 0;
}

.controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

select, .exclude-input {
  background: #333;
  border: 2px solid #777;
  border-bottom: 4px solid #555;
  color: white;
  padding: 12px;
  font-size: 12px;
  outline: none;
  max-width: 220px;
}

select:focus, input:focus {
  border-color: var(--green);
}

/* CHAT */

.chat {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  background: rgba(0,0,0,.82);
  border: 3px solid var(--stone);
  box-shadow: inset 0 0 0 2px #252525;
  padding: 25px;
  display: flex;
  flex-direction: column;
}

.chat-inner {
  width: 100%;
  max-width: 900px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 22px;
}

/* WELCOME */

.welcome {
  margin: auto;
  max-width: 650px;
  text-align: center;
  padding: 30px 15px;
}

.welcome h2 {
  color: var(--yellow);
  font-size: 25px;
  line-height: 1.6;
  text-shadow: 3px 3px #000;
  margin-bottom: 15px;
}

.welcome p {
  color: #ddd;
  font-size: 14px;
  line-height: 2.2;
  text-shadow: 2px 2px #000;
}

.suggestions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-top: 30px;
}

.suggestion {
  background: #303030;
  color: white;
  border: 2px solid #777;
  border-bottom: 5px solid #555;
  padding: 15px;
  font-size: 12px;
  line-height: 1.9;
  text-align: left;
  cursor: pointer;
  transition: .15s;
}

.suggestion:hover {
  background: #416d37;
  border-color: #8bc96b;
  transform: translateY(-2px);
}

.suggestion span {
  display: block;
  font-size: 21px;
  margin-bottom: 12px;
}

/* MESSAGES */

.msg {
  font-size: 12px;
  line-height: 2;
  overflow-wrap: anywhere;
}

.user {
  align-self: flex-end;
  max-width: 78%;
  background: #315a31;
  border: 2px solid #76a957;
  border-bottom: 5px solid #264426;
  padding: 12px 16px;
  color: white;
  text-shadow: 1px 1px #000;
  white-space: pre-wrap;
}

.bot {
  align-self: stretch;
  background: #242424;
  border: 2px solid #666;
  border-bottom: 5px solid #444;
  padding: 17px;
}

.bot-top {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 17px;
  padding-bottom: 12px;
  border-bottom: 1px solid #555;
}

.bot-avatar {
  width: 35px;
  height: 35px;
  background: #416d37;
  border: 2px solid #83b966;
  display: grid;
  place-items: center;
  font-size: 12px;
}

.bot-avatar img {
  width: 28px;
  height: 28px;
  object-fit: contain;
  image-rendering: pixelated;
}

.bot-name {
  font-size: 14px;
  color: var(--green);
}

.status {
  margin-left: auto;
  padding: 7px 12px;
  font-size: 10px;
  border: 2px solid;
  text-align: center;
}

.status-ok {
  color: #8cdb70;
  border-color: #477d37;
  background: #203c20;
}

.status-abstain {
  color: #ff8b82;
  border-color: #c94b43;
  background: #4a211f;
}

.status-no-ret {
  color: #ffd16c;
  border-color: #98752e;
  background: #493919;
}

.bot-answer {
  color: #eee;
  font-size: 12px;
  line-height: 2.2;
  white-space: pre-wrap;
}

/* SECTIONS */

.section {
  margin-top: 20px;
  padding-top: 15px;
  border-top: 1px solid #505050;
}

.section-label {
  font-size: 12px;
  color: var(--yellow);
  text-transform: uppercase;
  margin-bottom: 12px;
  text-shadow: 1px 1px #000;
}

.citations {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.cite-btn {
  background: #383838;
  border: 2px solid #888;
  border-bottom: 4px solid #555;
  color: #9bdc7d;
  padding: 7px 12px;
  font-size: 12px;
  cursor: pointer;
}

.cite-btn:hover {
  background: #416d37;
  border-color: #8bc96b;
  color: white;
}

details {
  margin-top: 13px;
  background: #303030;
  border: 2px solid #666;
}

summary {
  padding: 13px;
  color: var(--yellow);
  font-size: 12px;
  cursor: pointer;
}

summary:hover {
  background: #414141;
}

.detail-content {
  padding: 0 13px 13px;
}

.reasoning {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.step {
  background: #202020;
  border: 1px solid #555;
  padding: 12px;
}

.step-heading {
  color: var(--yellow);
  font-size: 12px;
  margin-bottom: 8px;
}

.step-claim {
  color: #ddd;
  font-size: 12px;
  line-height: 2;
}

.rule-tag {
  display: inline-block;
  background: #464078;
  border: 1px solid #8d80ca;
  color: white;
  padding: 3px 6px;
  font-size: 11px;
  margin-right: 5px;
}

/* COMPOSER */

.composer-area {
  background: rgba(0,0,0,.9);
  border: 3px solid var(--stone);
  padding: 12px;
  box-shadow: inset 0 0 0 2px #252525;
}

.composer {
  display: flex;
  gap: 12px;
}

.composer input {
  flex: 1;
  min-width: 0;
  background: #303030;
  color: white;
  border: 2px solid #777;
  border-bottom: 4px solid #555;
  outline: none;
  padding: 13px;
  font-size: 12px;
}

.composer input::placeholder {
  color: #aaa;
}

.send {
  background: #568e3f;
  border: 2px solid #91c76b;
  border-bottom: 5px solid #315b2a;
  color: white;
  padding: 0 23px;
  cursor: pointer;
  font-size: 12px;
  text-shadow: 2px 2px #315b2a;
}

.send:hover {
  background: #70aa4f;
}

.send:disabled {
  opacity: .5;
  cursor: wait;
}

.disclaimer {
  color: #999;
  font-size: 8px;
  text-align: center;
  margin-top: 14px;
}

/* CHUNK INSPECTOR */

.drawer {
  width: 350px;
  flex-shrink: 0;
  background: rgba(0,0,0,.9);
  border-left: 3px solid #777;
  padding: 17px;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.drawer-header {
  padding: 13px;
  background: #303030;
  border: 2px solid #777;
  border-bottom: 5px solid #555;
  display: flex;
  align-items: center;
  gap: 12px;
}

.drawer-icon img {
  width: 28px;
  height: 28px;
  object-fit: contain;
  image-rendering: pixelated;
}

.drawer-header h3 {
  font-size: 14px;
  color: var(--yellow);
  margin: 0;
}

.drawer-header p {
  font-size: 11px;
  color: #aaa;
  margin: 7px 0 0;
}

.chunk-meta {
  margin-top: 20px;
  color: var(--green);
  font-size: 12px;
  line-height: 2;
}

.chunk-empty {
  margin: auto 0;
  text-align: center;
  color: #aaa;
  font-size: 12px;
  line-height: 2.2;
  padding: 20px;
}

.chunk-empty span {
  display: block;
  font-size: 40px;
  margin-bottom: 12px;
}

.chunk-content {
  background: #262626;
  border: 2px solid #666;
  border-bottom: 5px solid #444;
  padding: 14px;
  color: #ddd;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font-size: 12px;
  line-height: 2;
  min-height: 120px;
  height: auto;
  max-height: none;
  margin-top: 12px;
  flex-shrink: 0;
}

/* SCROLLBAR */

::-webkit-scrollbar {
  width: 12px;
}

::-webkit-scrollbar-track {
  background: #171717;
}

::-webkit-scrollbar-thumb {
  background: #666;
  border: 2px solid #171717;
}

/* RESPONSIVE */

@media(max-width: 950px) {
  .drawer {
    width: 280px;
  }

  .exclude-input {
    display: none;
  }
}

@media(max-width: 700px) {
  body {
    overflow: auto;
  }

  .main {
    height: 100dvh;
    padding: 8px;
  }

  .drawer {
    display: none;
  }

  header {
    flex-wrap: wrap;
    padding: 12px;
  }

  .brand h1 {
    font-size: 12px;
  }

  .brand p {
    font-size: 7px;
  }

  .controls {
    width: 100%;
  }

  .controls select {
    width: 100%;
    max-width: none;
  }

  .chat {
    padding: 13px;
  }

  .welcome h2 {
    font-size: 17px;
  }

  .welcome p {
    font-size: 12px;
  }

  .suggestions {
    grid-template-columns: 1fr;
  }

  .user {
    max-width: 90%;
  }

  .bot {
    padding: 14px;
  }

  .status {
    font-size: 10px;
  }
}
</style>
</head>

<body>

<div class="main">

  <header>
    <div class="brand">
      <div class="brand-icon">
        <img src="/assets/pickaxe.png" alt="Pickaxe">
      </div>
      <div>
        <h1>Minecraft Village Trading League</h1>
        <p>Tugas Besar Milestone 2 IF4070 Representasi Penalaran dan Pengetahuan</p>
      </div>
    </div>

    <div class="controls">
      <select id="mode">
        <option value="rag">RAG Lengkap</option>
        <option value="no_ret">Tanpa Retrieval</option>
      </select>

      <input
        class="exclude-input"
        type="text"
        id="exclude"
        placeholder="Kecualikan chunk..."
      >
    </div>
  </header>

  <div class="chat" id="chat">

    <div class="welcome" id="welcome">

      <h2>Selamat Datang! Apa yang Bisa Aku Bantu?</h2>

      <p>
        Aku adalah Lorekeeper, asisten AI yang siap membantu menjelajahi aturan, individu, dan informasi terkait Minecraft Village Trading League.
      </p>

      <div class="suggestions">

        <button class="suggestion"
          onclick="askSuggestion('Apa saja aturan yang berlaku di Pasar Villager?')">
          Apa saja aturan yang berlaku?
        </button>

        <button class="suggestion"
          onclick="askSuggestion('Jelaskan individu yang terlibat dalam Pasar Villager.')">
          Siapa saja individu yang terlibat?
        </button>

        <button class="suggestion"
          onclick="askSuggestion('Bagaimana mekanisme pelanggaran aturan di Pasar Villager?')">
          Bagaimana mekanisme pelanggaran aturan?
        </button>

        <button class="suggestion"
          onclick="askSuggestion('Apa bukti yang mendukung aturan tertentu dalam korpus?')">
          Tunjukkan bukti dari dokumen.
        </button>

      </div>
    </div>

    <div class="chat-inner" id="chatInner"></div>

  </div>

  <div class="composer-area">

    <form class="composer" id="askForm">
      <input
        type="text"
        id="question"
        placeholder="Tanya Lorekeeper..."
        required
        autocomplete="off"
      >

      <button class="send" id="sendBtn" type="submit">
        Kirim >
      </button>
    </form>

  </div>

</div>

<aside class="drawer">

  <div class="drawer-header">
    <div class="drawer-icon">
      <img src="/assets/book.png" alt="Book">
    </div>
    <div>
      <h3>SUMBER PENGETAHUAN</h3>
      <p>Detail Chunk</p>
    </div>
  </div>

  <div id="chunkMeta" class="chunk-empty">
    <strong>Tidak Ada Sumber Pengetahuan yang Dilihat</strong>
    <br>
    Klik sitasi pada balasan AI untuk melihat sumbernya.
  </div>

  <pre id="chunkContent" class="chunk-content" style="display:none"></pre>

</aside>

<script>
let CHUNKS = {};

fetch('/api/chunks')
  .then(r => {
    if (!r.ok) throw new Error('Gagal memuat chunks');
    return r.json();
  })
  .then(data => { CHUNKS = data; })
  .catch(err => console.error(err));

function escapeHTML(value) {
  return String(value ?? '').replace(/[&<>"']/g, char => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  })[char]);
}

function showChunk(id) {
  const c = CHUNKS[id];
  const meta = document.getElementById('chunkMeta');
  const content = document.getElementById('chunkContent');

  if (!c) {
    meta.textContent = `Chunk ${id} tidak ditemukan`;
    content.style.display = 'none';
    return;
  }

  meta.className = 'chunk-meta';
  meta.textContent = `ID: ${c.id} | SUMBER: ${c.sumber}`;
  content.textContent = c.teks;
  content.style.display = 'block';
}

function citeButtons(ids) {
  if (!ids || !ids.length) {
    return '<span style="color:#aaa">-</span>';
  }

  return ids.map(id =>
    `<button type="button" class="cite-btn" data-chunk="${escapeHTML(id)}">${escapeHTML(id)}</button>`
  ).join('');
}

function appendUser(text) {
  const div = document.createElement('div');
  div.className = 'msg user';
  div.textContent = text;
  document.getElementById('chatInner').appendChild(div);
}

function appendBot(data, tanpaRet) {
  const div = document.createElement('div');
  div.className = 'msg bot';

  const answer = escapeHTML(data.jawaban);

  if (tanpaRet) {
    div.innerHTML = `
      <div class="bot-top">
        <div class="bot-avatar">
          <img src="/assets/lorekeeper.png" alt="Bot Avatar">
        </div>
        <div>
          <div class="bot-name">LOREKEEPER</div>
        </div>
        <span class="status status-no-ret">Tanpa Retrieval</span>
      </div>
      <div class="bot-answer">${answer}</div>
    `;
  } else {
    const badge = data.abstain
      ? '<span class="status status-abstain">Bukti Tidak Cukup di Korpus</span>'
      : '<span class="status status-ok">Terverifikasi oleh Korpus</span>';

    const steps = (data.langkah_penalaran || []).map((s, i) => `
      <div class="step">
        <div class="step-heading">LANGKAH ${i + 1}</div>
        <div class="step-claim">
          ${s.aturan ? `<span class="rule-tag">${escapeHTML(s.aturan)}</span>` : ''}
          ${escapeHTML(s.klaim)}
        </div>
        <div class="citations" style="margin-top:12px">
          ${citeButtons(s.sitasi)}
        </div>
      </div>
    `).join('');

    div.innerHTML = `
      <div class="bot-top">
        <div class="bot-avatar">
          <img src="/assets/lorekeeper.png" alt="Bot Avatar">
        </div>
        <div>
          <div class="bot-name">LOREKEEPER</div>
        </div>
        ${badge}
      </div>

      <div class="bot-answer">${answer}</div>

      <div class="section">
        <div class="section-label">SITASI</div>
        <div class="citations">${citeButtons(data.sitasi)}</div>
      </div>

      ${steps ? `
        <details>
          <summary>LANGKAH PENALARAN (${data.langkah_penalaran.length})</summary>
          <div class="detail-content reasoning">${steps}</div>
        </details>
      ` : ''}

      <details>
        <summary>CHUNK TERAMBIL (${(data.chunk_terambil || []).length})</summary>
        <div class="detail-content">
          <div class="citations">${citeButtons(data.chunk_terambil)}</div>
        </div>
      </details>
    `;
  }

  div.addEventListener('click', e => {
    const btn = e.target.closest('[data-chunk]');
    if (btn) showChunk(btn.dataset.chunk);
  });

  document.getElementById('chatInner').appendChild(div);

  const chat = document.getElementById('chat');
  chat.scrollTop = chat.scrollHeight;
}

function askSuggestion(text) {
  document.getElementById('question').value = text;
  document.getElementById('askForm').requestSubmit();
}

document.getElementById('askForm').addEventListener('submit', async e => {
  e.preventDefault();

  const qInput = document.getElementById('question');
  const btn = document.getElementById('sendBtn');
  const pertanyaan = qInput.value.trim();

  if (!pertanyaan) return;

  const tanpaRet = document.getElementById('mode').value === 'no_ret';

  const kecualikan = document.getElementById('exclude')
    .value.trim().split(/[\s,]+/).filter(Boolean);

  document.getElementById('welcome').style.display = 'none';

  appendUser(pertanyaan);
  qInput.value = '';

  btn.disabled = true;
  btn.textContent = '...';

  try {
    const res = await fetch('/api/ask', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        pertanyaan,
        tanpa_retrieval: tanpaRet,
        kecualikan
      })
    });

    const payload = await res.json();

    if (!res.ok) {
      throw new Error(payload.error || 'Gagal memproses permintaan');
    }

    appendBot(payload.keluaran, tanpaRet);

  } catch (err) {
    appendBot({
      jawaban: 'Error: ' + err.message,
      abstain: true
    }, false);

  } finally {
    btn.disabled = false;
    btn.textContent = 'Kirim >';
    qInput.focus();
  }
});
</script>

</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    chunks_map = {}
    
    def _send_json(self, status, obj):
      body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
      self.send_response(status)
      self.send_header("Content-Type", "application/json; charset=utf-8")
      self.send_header("Content-Length", str(len(body)))
      self.end_headers()
      self.wfile.write(body)

    def do_GET(self):
      if self.path == "/":
          body = HTML_PAGE.encode("utf-8")
          self.send_response(200)
          self.send_header("Content-Type", "text/html; charset=utf-8")
          self.send_header("Content-Length", str(len(body)))
          self.end_headers()
          self.wfile.write(body)
      elif self.path == "/api/chunks":
          self._send_json(200, self.chunks_map)
      elif self.path.startswith("/assets/"):
        filename = self.path.removeprefix("/assets/")
        filepath = os.path.join("assets", filename)

        if os.path.isfile(filepath):
            content_type = "image/png" if filename.endswith(".png") else "image/jpeg"

            with open(filepath, "rb") as f:
                body = f.read()

            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)
      else:
          self.send_error(404)

    def do_POST(self):
        if self.path != "/api/ask":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        req = json.loads(self.rfile.read(length).decode("utf-8"))
        try:
            keluaran, peringatan = jalankan(
                req["pertanyaan"],
                tanpa_retrieval=bool(req.get("tanpa_retrieval", False)),
                kecualikan=req.get("kecualikan") or [],
            )
            self._send_json(200, {"keluaran": keluaran, "peringatan": peringatan})
        except Exception as e:
            self._send_json(500, {"error": str(e)})

    def log_message(self, format, *args):
        pass


def main():
    daftar = korpus.muat_chunk()
    Handler.chunks_map = {c["id"]: c for c in daftar}
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}"
    print(f"Antarmuka (UI) RAG berjalan di {url} (Tekan Ctrl+C untuk berhenti)")
    webbrowser.open(url)
    server.serve_forever()


if __name__ == "__main__":
    main()