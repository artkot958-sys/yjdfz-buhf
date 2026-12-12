"""Tiny static file server that exposes the rendered videos as one-click downloads."""
import os
import subprocess
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")
ROOT = os.path.abspath(ROOT)

INDEX = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Farm Dance Party — download</title>
<style>
 body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
      font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
      background:linear-gradient(160deg,#0f2c1a,#123a24 45%,#1d4d2e);color:#fff;}
 .card{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);
       border-radius:24px;padding:40px 44px;max-width:640px;backdrop-filter:blur(8px);
       box-shadow:0 24px 60px rgba(0,0,0,.35);}
 h1{margin:0 0 6px;font-size:30px} p.sub{margin:0 0 26px;color:#bfe8c9;font-size:15px}
 a.btn{display:flex;align-items:center;justify-content:space-between;gap:16px;
       text-decoration:none;color:#12301c;background:#ffd84d;border-radius:16px;
       padding:16px 20px;margin:12px 0;font-weight:700;font-size:17px;
       box-shadow:0 8px 20px rgba(0,0,0,.25);transition:transform .12s;}
 a.btn:hover{transform:translateY(-2px)}
 a.btn span.meta{font-weight:500;font-size:13px;opacity:.7}
 a.btn.alt{background:#8fe3a4}
 img{width:100%;border-radius:14px;margin-top:22px;display:block}
</style></head>
<body><div class="card">
<h1>🐮 Farm Dance Party</h1>
<p class="sub">AI video · English voiceover · original music · 1920×1080 · 1:12</p>
<a class="btn" href="farm_dance_party.mp4?download" download>⬇ Full quality (1080p, 47 MB) <span class="meta">MP4</span></a>
<a class="btn alt" href="farm_dance_party_web.mp4?download" download>⬇ Light version (22 MB) <span class="meta">MP4</span></a>
<a class="btn" href="thumbnail.jpg?download" download>⬇ Thumbnail <span class="meta">JPG</span></a>
<img src="thumbnail.jpg" alt="thumbnail">
</div></body></html>
"""


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def _clean(self):
        return self.path.split("?", 1)[0]

    def do_HEAD(self):
        self.path = self._clean()
        super().do_HEAD()

    def do_GET(self):
        raw = self.path
        self.path = self._clean()
        must_download = "download" in raw.split("?", 1)[1] if "?" in raw else False
        if must_download and self.path.lower().endswith((".mp4", ".jpg", ".png")):
            self._force_download = True
        if self.path in ("/", "/index.html"):
            body = INDEX.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def end_headers(self):
        if getattr(self, "_force_download", False) and self.path.lower().endswith((".mp4", ".jpg", ".png")):
            name = os.path.basename(self.path)
            self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)
    print("serving", ROOT, "on 0.0.0.0:8080", flush=True)
    srv.serve_forever()
