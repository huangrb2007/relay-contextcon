"""Tiny web dashboard (stdlib http.server). Run demo, then serve state."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from .demo import run_demo

HTML = """<!doctype html><meta charset=utf-8><title>Relay — One Memory, Every Coding Agent</title>
<style>body{font-family:system-ui;margin:2rem;background:#0f1115;color:#e6e6e6}
.card{background:#1a1d24;border-radius:12px;padding:1rem;margin:.6rem 0}
.tag{font-size:.75rem;padding:.1rem .5rem;border-radius:99px;background:#2b6cb0}
.deadend{background:#9b2c2c}.fix{background:#276749}.decision{background:#6b46c1}
small{color:#9aa}</style>
<h1>Relay — One Memory, Every Coding Agent</h1>
<p>Claude Code · Codex · Antigravity sharing one Meko datapack</p>
<div id=metrics class=card></div><div id=mem></div>
<script>
fetch('/api/state').then(r=>r.json()).then(s=>{
 document.getElementById('metrics').innerHTML=
  `<b>${s.report.memories}</b> memories · <b>${s.report.deadends_blocked}</b> dead ends blocked · `+
  `tokens saved <b>${s.report.tokens_saved}</b> (${s.report.savings_pct}% vs re-briefing)`;
 document.getElementById('mem').innerHTML=s.memories.map(m=>
  `<div class=card><span class="tag ${m.kind}">${m.kind}</span> <b>${m.title}</b>
   <small>by ${m.agent}${m.collective?' · collective':''}</small><p>${m.body}</p></div>`).join('');
});
</script>"""


def serve(port=8765):
    relay, _ = run_demo(verbose=False)

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/api/state":
                body = json.dumps({"report": relay.report(),
                                   "memories": relay.meko.memory_get_all()}).encode()
                ctype = "application/json"
            elif u.path == "/api/search":
                q = parse_qs(u.query).get("q", [""])[0]
                body = json.dumps(relay.recall("dashboard", q)).encode()
                ctype = "application/json"
            else:
                body, ctype = HTML.encode(), "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    print(f"Dashboard: http://127.0.0.1:{port}")
    HTTPServer(("127.0.0.1", port), H).serve_forever()


if __name__ == "__main__":
    serve()
