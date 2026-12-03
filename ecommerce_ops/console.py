"""Read-only loopback view of the existing operations database."""
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

from .operations_cli import snapshot


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
            self.send_error(404)
            return
        # Avoid implicit use of this operator's session by unrelated websites.
        if self.headers.get("Sec-Fetch-Site") not in {None, "none", "same-origin"}:
            self.send_error(403)
            return
        sections = snapshot()
        sections["tasks"] = [{key: value for key, value in row.items() if key != "result"}
                             for row in sections["tasks"]]
        content = "".join(f"<section><h2>{escape(name.title())}</h2>"
                          f"<pre>{escape(json.dumps(data, indent=2, ensure_ascii=False))}</pre></section>"
                          for name, data in sections.items())
        page = ("<!DOCTYPE html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                "<title>Ecommerce Operations</title><style>body{font:16px system-ui;color:#15252d;"
                "background:#eef4f4;margin:3rem auto;padding:0 1rem;max-width:72rem}"
                "section{background:white;padding:1rem;margin:1rem 0;border-radius:.6rem}"
                "pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>Ecommerce Operations</h1>" + content)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(page.encode())


def serve(port):
    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
