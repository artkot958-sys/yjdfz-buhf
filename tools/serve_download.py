"""Tiny static file server that exposes the rendered videos as one-click downloads."""
import os
import subprocess
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "output")
ROOT = os.path.abspath(ROOT)

INDEX = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI kids videos — download</title>
<style>
 body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;
      font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
      background:linear-gradient(160deg,#0f2c1a,#123a24 45%,#1d4d2e);color:#fff;padding:28px 0;}
 .wrap{max-width:760px;width:calc(100% - 48px)}
 h1{margin:0 0 4px;font-size:28px} p.sub{margin:0 0 22px;color:#bfe8c9;font-size:15px}
 .card{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.18);
       border-radius:22px;padding:22px 24px 26px;margin-bottom:20px;
       box-shadow:0 20px 50px rgba(0,0,0,.32);}
 .card h2{margin:0 0 2px;font-size:20px;display:flex;align-items:center;gap:10px}
 .card p.m{margin:0 0 16px;font-size:13px;color:#bfe8c9}
 img{width:100%;border-radius:14px;margin-bottom:16px;display:block}
 a.btn{display:flex;align-items:center;justify-content:space-between;gap:14px;
       text-decoration:none;color:#12301c;background:#ffd84d;border-radius:14px;
       padding:13px 16px;margin:9px 0;font-weight:700;font-size:15.5px;
       box-shadow:0 8px 18px rgba(0,0,0,.22);transition:transform .12s;}
 a.btn:hover{transform:translateY(-2px)}
 a.btn span.meta{font-weight:500;font-size:12.5px;opacity:.7}
 a.btn.alt{background:#8fe3a4}
 a.btn.thumb{background:#fff}
 .hint{margin:14px 0 0;font-size:12px;color:#9cc9a8}
</style></head>
<body><div class="wrap">
<h1>🎬 AI kids videos</h1>
<p class="sub">English voiceover · original music · 1920×1080 · 30 fps</p>

<div class="card" style="border-color:#ffd84d">
 <h2>⬇ Всё сразу</h2>
 <p class="m">2 обложки + 2 лёгких видео + метаданные · ZIP · 40 МБ</p>
 <a class="btn" href="all_videos_pack.zip?download">⬇ Скачать архив <span class="meta">ZIP</span></a>
</div>

<div class="card">
 <h2>🐮🍎 2 · Fruit Counting Party</h2>
 <p class="m">numbers 1–6 · colours · smoothie finale · 1:15</p>
 <img src="cover_fruit.jpg" alt="fruit cover">
 <a class="btn" href="fruit_counting_party.mp4?download">⬇ Full quality (1080p, 41 MB) <span class="meta">MP4</span></a>
 <a class="btn alt" href="fruit_counting_party_web.mp4?download">⬇ Light version (19 MB) <span class="meta">MP4</span></a>
 <a class="btn thumb" href="cover_fruit.jpg?download">⬇ Cover 1280×720 <span class="meta">JPG</span></a>
</div>

<div class="card">
 <h2>🐮 1 · Farm Dance Party</h2>
 <p class="m">six dancing animals · day to sunset · 1:12</p>
 <img src="cover_farm.jpg" alt="farm cover">
 <a class="btn" href="farm_dance_party.mp4?download">⬇ Full quality (1080p, 47 MB) <span class="meta">MP4</span></a>
 <a class="btn alt" href="farm_dance_party_web.mp4?download">⬇ Light version (22 MB) <span class="meta">MP4</span></a>
 <a class="btn thumb" href="cover_farm.jpg?download">⬇ Cover 1280×720 <span class="meta">JPG</span></a>
</div>

<p class="hint">Сервер работает, пока жива эта сессия. Постоянные ссылки — на GitHub: github.com/artkot958-sys/yjdfz-buhf → output/</p>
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
