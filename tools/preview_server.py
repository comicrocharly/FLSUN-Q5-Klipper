#!/usr/bin/env python3
"""Serve the browser orientation tool and save orientations.

Usage:
    python3 tools/preview_server.py [port]

Serves docs/preview/ (index.html + models.json) on
http://127.0.0.1:<port>/ and accepts POST /save-orientations, which
merges the posted front-view rotations into
docs/preview/orientations.json -- the file scripts/render_models.py
reads when making the screenshots.

First export the model data with:
    python3 scripts/export_preview.py
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent / "docs" / "preview"
ORIENTATIONS = ROOT / "orientations.json"

MIME = {
    ".html": "text/html; charset=utf-8",
    ".json": "application/json",
    ".js": "text/javascript",
    ".css": "text/css",
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep the console quiet
        sys.stderr.write(f"{self.address_string()} {fmt % args}\n")

    def do_GET(self):
        rel = urlparse(self.path).path.lstrip("/") or "index.html"
        path = (ROOT / rel).resolve()
        if not str(path).startswith(str(ROOT.resolve())) or not path.is_file():
            self.send_error(404, "not found")
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", MIME.get(path.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if urlparse(self.path).path != "/save-orientations":
            self.send_error(404, "not found")
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            incoming = json.loads(self.rfile.read(length))
        except ValueError:
            self.send_error(400, "bad json")
            return
        if not isinstance(incoming, dict):
            self.send_error(400, "expected a JSON object")
            return
        try:
            saved = json.loads(ORIENTATIONS.read_text()) if ORIENTATIONS.is_file() else {}
        except ValueError:
            saved = {}
        for slug, views in incoming.items():
            if isinstance(views, dict):
                saved.setdefault(slug, {}).update(views)
        ORIENTATIONS.write_text(json.dumps(saved, indent=2))
        print(f"saved orientations for {sorted(incoming)} -> {ORIENTATIONS}", flush=True)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok": true}')


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    if not (ROOT / "models.json").is_file():
        print("docs/preview/models.json not found -- run "
              "python3 scripts/export_preview.py first", file=sys.stderr)
        sys.exit(1)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
