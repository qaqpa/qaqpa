"""Маленький HTTP API на стандартной библиотеке: его можно вызывать из проекта на любом языке.

POST /scan  {"code": "...", "lang": "js", "level": "normal", "ui": "ru"}            → {"findings": [...]}
POST /scan  {"files": {"src/app.js": "...", "api/main.py": "..."}, "level": "high"} → {"findings": [...]}
GET  /health
Присланный код только читается: не выполняется и не сохраняется.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import __version__
from .model import LANGS, load
from .scan import LEVELS, scan_text
from .split import language

LIMIT = 5_000_000


class Bad(Exception):
    pass


def handle(req: object) -> dict:
    if not isinstance(req, dict):
        raise Bad("нужен JSON-объект")
    level, ui = req.get("level", "normal"), req.get("ui", "ru")
    if level not in LEVELS:
        raise Bad("level: " + ", ".join(LEVELS))
    if "files" in req:
        if not isinstance(req["files"], dict):
            raise Bad("files: объект «путь → текст»")
        jobs = [(p, language(p), t) for p, t in req["files"].items()]
    else:
        lang = req.get("lang")
        if lang not in LANGS:
            raise Bad("lang: " + ", ".join(LANGS))
        jobs = [(req.get("file", "<text>"), lang, req.get("code"))]
    found = []
    for path, lang, text in jobs:
        if not isinstance(text, str):
            raise Bad("код должен быть строкой")
        if lang:
            found += scan_text(text.replace("\r\n", "\n"), lang, str(path), level, ui)
    found.sort(key=lambda f: -f.confidence)
    return {"version": __version__, "findings": [f.dict() for f in found]}


class Handler(BaseHTTPRequestHandler):
    server_version = "Qalqan"

    def reply(self, code: int, body: dict) -> None:
        b = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self) -> None:
        self.reply(200, {"ok": True, "version": __version__}) if self.path == "/health" else self.reply(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/scan":
            return self.reply(404, {"error": "not found"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n <= LIMIT:
                return self.reply(413, {"error": f"тело запроса: от 1 до {LIMIT} байт"})
            self.reply(200, handle(json.loads(self.rfile.read(n))))
        except (Bad, ValueError) as e:
            self.reply(400, {"error": str(e)})

    def log_message(self, *a) -> None:
        pass


def serve(host: str = "127.0.0.1", port: int = 8017) -> None:
    load()
    print(f"Qalqan слушает http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
