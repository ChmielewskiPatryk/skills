#!/usr/bin/env python3
"""Local interactive plan editor: shows a Markdown plan in the browser, a popup sends
change requests to headless Claude Code (claude -p), which edits the file or asks back.

Usage: plan-editor.py PATH/TO/PLAN.md [port]   -> open http://127.0.0.1:8765
"""
import json, os, subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLAN = os.path.abspath(sys.argv[1])
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
CWD = os.path.dirname(PLAN)

PROMPT = """Edytujesz plan implementacji w pliku {plan}. Zmieniaj WYŁĄCZNIE ten plik.
Możesz czytać kod w repozytorium, żeby sprawdzić fakty.
Fragment planu zaznaczony przez użytkownika:
«{section}»
Uwaga użytkownika do tego fragmentu:
{text}

Jeśli uwaga jest jasna: wprowadź zmianę narzędziem Edit i odpisz 1-3 zdaniami, co zmieniłeś.
Jeśli czegoś brakuje albo uwaga jest sprzeczna z analizą/kodem: NIE zmieniaj pliku, odpisz
zaczynając od "PYTANIE:" i zadaj konkretne pytanie. Odpowiadaj po polsku, zwięźle."""

PAGE = r"""<!DOCTYPE html><html lang="pl"><head><meta charset="utf-8"><title>Plan</title>
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<style>
/* Claude Code console look; dark default, light via [data-theme=light] */
:root{--bg:#141413;--panel:#1a1915;--fg:#e8e6e1;--mut:#9a978f;--dim:#6b6861;--line:#33312c;--line2:#4a4740;--acc:#d97757;--code:#24231f;--ok:#7ec699;--err:#ff7b72;--sel:#d9775755}
[data-theme=light]{--bg:#f5f4ef;--panel:#ffffff;--fg:#1f1e1d;--mut:#5e5d59;--dim:#8a8883;--line:#e3e0d8;--line2:#c9c5bb;--acc:#c15f3c;--code:#f0eee8;--ok:#2f8a4f;--err:#c4322b;--sel:#d9775740}
*{box-sizing:border-box}
html,body{background:var(--bg)}
body{margin:0;color:var(--fg);font:14px/1.65 "JetBrains Mono","Cascadia Code",Consolas,monospace;transition:background .2s,color .2s}
::selection{background:var(--sel)}
.top{position:sticky;top:0;z-index:5;display:flex;justify-content:space-between;align-items:center;padding:10px 20px;background:var(--bg);border-bottom:1px solid var(--line);color:var(--mut);font-size:12px}
.top b{color:var(--acc)}
#theme{cursor:pointer;border:1px solid var(--line2);border-radius:8px;padding:3px 10px;background:none;color:var(--mut);font:inherit}
#theme:hover{color:var(--fg);border-color:var(--mut)}
#plan{max-width:1400px;margin:2rem auto 4rem;padding:1.5rem 2rem;background:var(--panel);border:1px solid var(--line);border-radius:14px}
h1,h2,h3,h4{font-weight:700;line-height:1.35}
h1{font-size:1.35rem;color:var(--acc)}h1:before{content:"✻ "}
h2{font-size:1.1rem;margin-top:2em;padding-bottom:.35em;border-bottom:1px dashed var(--line2)}h2:before{content:"⏺ ";color:var(--acc)}
h3{font-size:1rem;color:var(--mut)}h3:before{content:"⎿ ";color:var(--dim)}
a{color:var(--acc)}strong{color:var(--fg)}
li::marker{color:var(--dim)}
table{border-collapse:collapse;margin:1em 0;font-size:.95em;display:block;max-width:100%;overflow-x:auto}  /* wider tables scroll inside the panel */
th{color:var(--acc);text-align:left;font-weight:600}td,th{border:1px solid var(--line);padding:5px 9px;vertical-align:top}
code{background:var(--code);padding:.1em .35em;border-radius:5px;color:var(--ok)}
pre{background:var(--code);padding:12px 14px;border-radius:10px;overflow:auto;border:1px solid var(--line)}pre code{padding:0;background:none}
blockquote{margin:1em 0;padding:.1em 1em;border-left:2px solid var(--acc);color:var(--mut)}
hr{border:0;border-top:1px dashed var(--line2)}
input[type=checkbox]{accent-color:var(--acc)}
#menu{position:fixed;display:none;background:var(--panel);color:var(--fg);border:1px solid var(--line2);border-radius:10px;box-shadow:0 8px 24px #0005;padding:7px 14px;cursor:pointer;z-index:9}
#menu:hover{border-color:var(--acc)}
#dlg{width:min(760px,92vw);padding:0;border:1px solid var(--line2);border-radius:14px;background:var(--panel);color:var(--fg);box-shadow:0 20px 60px #0006;font:inherit}
#dlg::backdrop{background:#0007;backdrop-filter:blur(2px)}
.bar{display:flex;justify-content:space-between;padding:10px 16px;border-bottom:1px solid var(--line);color:var(--mut);font-size:12px}
.bar b{color:var(--acc)}.x{cursor:pointer}.x:hover{color:var(--fg)}
#body{max-height:60vh;overflow:auto;padding:12px 16px}
#sec{white-space:pre-wrap;color:var(--mut);border-left:2px solid var(--line2);padding-left:10px;margin-bottom:12px;max-height:18vh;overflow:auto}
.me,.ai,.err{white-space:pre-wrap;margin:10px 0}.me{color:var(--mut)}.me:before{content:"> ";color:var(--dim)}
.ai:before{content:"⏺ "}.err{color:var(--err)}.err:before{content:"⏺ "}
#busy{display:none;color:var(--acc);margin:10px 0}#busy i{color:var(--dim);font-style:normal}
.prompt{display:flex;gap:8px;margin:0 16px 8px;padding:8px 12px;border:1px solid var(--line2);border-radius:10px}
.prompt:focus-within{border-color:var(--mut)}.prompt span{color:var(--dim)}
#txt{flex:1;background:none;border:0;outline:0;resize:none;color:var(--fg);font:inherit;min-height:1.6em;max-height:30vh}
.hint{padding:0 18px 12px;color:var(--dim);font-size:12px}
#side{position:fixed;top:45px;right:0;bottom:0;width:270px;border-left:1px solid var(--line);background:var(--bg);overflow:auto;padding:12px}
#side h4{margin:0 0 8px;color:var(--mut);font-size:12px;font-weight:400}
#side h4:before{content:none}
.conv{position:relative;border:1px solid var(--line);border-radius:10px;padding:8px 28px 8px 10px;margin-bottom:8px;cursor:pointer;font-size:12px;background:var(--panel)}
.conv:hover,.conv.on{border-color:var(--acc)}
.conv .q{color:var(--mut);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.conv .st{margin-top:4px;color:var(--dim)}.conv .st.w{color:var(--acc)}.conv .st.ask{color:var(--err)}
.conv .del{position:absolute;top:6px;right:8px;color:var(--dim)}.conv .del:hover{color:var(--err)}
#empty{color:var(--dim);font-size:12px}
body{padding:0 270px 0 2rem}
</style></head><body>
<div class="top"><span><b>✻</b> plan · zaznacz tekst → prawy przycisk → Edytuj</span><button id="theme"></button></div>
<div id="plan"></div>
<aside id="side"><h4>rozmowy</h4><div id="convs"></div><div id="empty">brak – zaznacz tekst w planie i kliknij prawym → Edytuj</div></aside>
<div id="menu">✏️ Edytuj</div>
<dialog id="dlg">
  <div class="bar"><span><b>✻</b> Claude · edycja planu</span><span class="x" onclick="dlg.close()">esc ✕ (rozmowa zostaje z boku)</span></div>
  <div id="body"><div id="sec"></div><div id="log"></div><div id="busy"><span id="spin">✻</span> <span id="word">Myślę</span>… <i id="secs"></i></div></div>
  <div class="prompt"><span>❯</span><textarea id="txt" rows="1" placeholder="Co zmienić w zaznaczonym fragmencie?"></textarea></div>
  <div class="hint">enter – wyślij · shift+enter – nowa linia · esc – zamknij</div>
</dialog>
<script>
// conv = {id, section, session, msgs:[[cls,text]], working, t0, draft}; kept in localStorage so reload/close loses nothing
const KEY = 'convs:' + __PLAN__;  // separate history per plan file
let convs = JSON.parse(localStorage[KEY] || '[]').map(c => ({...c, working: false})), cur = null, pending = '';
const save = () => localStorage[KEY] = JSON.stringify(convs.map(({working, t0, ...c}) => c));
function setTheme(t) { document.documentElement.dataset.theme = t; theme.textContent = t === 'light' ? '☾ ciemny' : '☀ jasny'; localStorage.theme = t; }
setTheme(localStorage.theme || (matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'));
theme.onclick = () => setTheme(document.documentElement.dataset.theme === 'light' ? 'dark' : 'light');
async function load() {
  const md = await (await fetch('/plan')).text();
  plan.innerHTML = window.marked ? marked.parse(md) : '<pre>' + md.replace(/</g, '&lt;') + '</pre>';
}
// Right click on selected text -> own "Edytuj" menu; without selection the browser menu stays.
plan.addEventListener('contextmenu', e => {
  const s = getSelection().toString().trim();
  if (!s) return;
  e.preventDefault(); pending = s;
  menu.style.left = e.clientX + 'px'; menu.style.top = e.clientY + 'px'; menu.style.display = 'block';
});
document.addEventListener('click', () => menu.style.display = 'none');
menu.onclick = () => { const c = {id: Date.now(), section: pending, session: null, msgs: [], draft: ''}; convs.unshift(c); save(); openConv(c); };
function status(c) {
  if (c.working) return ['w', '✻ pracuje…'];
  const last = c.msgs[c.msgs.length - 1];
  if (!last) return ['', 'nowa'];
  if (last[0] === 'err') return ['ask', '⏺ błąd'];
  if (last[0] === 'ai' && last[1].trim().startsWith('PYTANIE')) return ['ask', '? Claude pyta'];
  return last[0] === 'ai' ? ['', '⏺ zrobione'] : ['', '> wysłane'];
}
function renderSide() {
  const convs_el = document.getElementById('convs'); convs_el.innerHTML = '';
  empty.style.display = convs.length ? 'none' : 'block';
  for (const c of convs) {
    const d = document.createElement('div'), [cls, st] = status(c);
    d.className = 'conv' + (cur === c && dlg.open ? ' on' : '');
    d.innerHTML = '<div class="q"></div><div class="st ' + cls + '"></div><span class="del" title="usuń">✕</span>';
    d.querySelector('.q').textContent = c.section; d.querySelector('.st').textContent = st;
    d.onclick = () => openConv(c);
    d.querySelector('.del').onclick = e => { e.stopPropagation(); if (c.working) return;
      convs = convs.filter(x => x !== c); if (cur === c) dlg.close(); save(); renderSide(); };
    convs_el.appendChild(d);
  }
}
function renderDlg() {
  if (!cur) return;
  sec.textContent = cur.section; log.innerHTML = '';
  for (const [cls, t] of cur.msgs) { const d = document.createElement('div'); d.className = cls; d.textContent = t; log.appendChild(d); }
  busy.style.display = cur.working ? 'block' : 'none';
  body.scrollTop = 1e9;
}
function openConv(c) {
  if (cur && cur !== c) cur.draft = txt.value;
  cur = c; txt.value = c.draft || ''; renderDlg();
  if (!dlg.open) dlg.showModal();
  txt.focus(); renderSide();
}
dlg.addEventListener('close', () => { if (cur) { cur.draft = txt.value; save(); } renderSide(); });
txt.addEventListener('input', () => { txt.style.height = 'auto'; txt.style.height = txt.scrollHeight + 'px'; });
txt.addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask(); } });
const GLYPHS = ['·', '✢', '✳', '✶', '✻', '✽', '✻', '✶', '✳', '✢'];
const WORDS = ['Myślę', 'Analizuję', 'Czytam plan', 'Kombinuję', 'Sprawdzam kod', 'Rozważam', 'Poprawiam'];
let tick = 0;
setInterval(() => {  // one animation loop for whichever conversation is shown
  if (!cur || !cur.working) return;
  spin.textContent = GLYPHS[tick++ % GLYPHS.length];
  if (tick % 25 === 0) word.textContent = WORDS[(tick / 25) % WORDS.length];
  secs.textContent = '(' + Math.round((Date.now() - cur.t0) / 1000) + 's · esc nie przerywa)';
}, 120);
async function ask() {
  const c = cur, text = txt.value.trim(); if (!c || !text || c.working) return;
  c.working = true; c.t0 = Date.now(); c.msgs.push(['me', text]); c.draft = ''; txt.value = ''; txt.style.height = 'auto';
  save(); renderDlg(); renderSide();
  try {
    const r = await fetch('/ask', {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({section: c.section, text, session: c.session})});
    const j = await r.json();
    c.session = j.session || c.session;
    c.msgs.push(j.error ? ['err', j.error] : ['ai', j.result]);
    await load();
  } catch (e) { c.msgs.push(['err', String(e)]); }
  c.working = false; save(); renderSide();
  if (cur === c && dlg.open) { renderDlg(); txt.focus(); }
}
renderSide(); load();
</script></body></html>"""


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.replace("__PLAN__", json.dumps(PLAN)), "text/html")
        elif self.path == "/plan":
            with open(PLAN, encoding="utf-8") as f:
                self._send(200, f.read(), "text/plain")
        else:
            self._send(404, "", "text/plain")

    def do_POST(self):
        # Only our own page may trigger Claude (blocks CSRF from other sites to localhost).
        origin = self.headers.get("Origin", "")
        if self.path != "/ask" or origin not in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}") \
                or not self.headers.get("Content-Type", "").startswith("application/json"):
            return self._send(403, '{"error":"forbidden"}', "application/json")
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        prompt = PROMPT.format(plan=PLAN, section=req.get("section", ""), text=req["text"]) \
            if not req.get("session") else req["text"]
        cmd = ["claude", "-p", prompt, "--output-format", "json", "--permission-mode", "acceptEdits",
               "--allowedTools", "Read", "Grep", "Glob", "Edit"]
        if req.get("session"):
            cmd += ["--resume", req["session"]]
        p = subprocess.run(cmd, cwd=CWD, capture_output=True, text=True, timeout=900)
        try:
            out = json.loads(p.stdout)
            resp = {"result": out.get("result", ""), "session": out.get("session_id")}
        except json.JSONDecodeError:
            resp = {"error": (p.stderr or p.stdout)[-2000:]}
        self._send(200, json.dumps(resp, ensure_ascii=False), "application/json")


if __name__ == "__main__":
    print(f"Plan: {PLAN}\nOtwórz http://127.0.0.1:{PORT}")
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
