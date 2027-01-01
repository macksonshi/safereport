"""Loopback-only same-origin application and local inference service."""
import argparse
import json
import pathlib
import secrets
import hmac
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from local_ner import LocalNER, InputLimit, MAX_CHARS, model_args
from socket import timeout
from local_writer import LocalWriter

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = {"/": "index.html", "/index.html": "index.html", "/src/style.css": "src/style.css",
          **{"/"+p: p for p in ("src/app.mjs", "src/review.mjs", "src/workflow.mjs",
              "src/context-model.mjs", "src/local-ai.mjs", "advanced/hybrid.mjs", "advanced/combined-risk.mjs", "src/reporting.mjs", "src/reporting-ui.mjs", "src/docx.mjs")}}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'"
MAX_BODY = 65536

class Server(HTTPServer):
    def __init__(self, port, model=None, desktop_token=None, writer=None):
        self.model = model
        self.writer = writer
        self.desktop_token = desktop_token
        super().__init__(("127.0.0.1", port), Handler)
        self.origin = f"http://127.0.0.1:{self.server_port}"
        self.host = self.origin.split("://")[1]
    def handle_error(self, request, client_address):
        # Never print request bodies, paths or model exception details.
        pass

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    server_version = "SafeReport"
    sys_version = ""
    def setup(self):
        super().setup()
        self.connection.settimeout(10)
    def log_message(self, *args):
        pass
    def send_error(self, code, message=None, explain=None):
        self.reply(code, {"error": "request_rejected"})
    def reply(self, code, data, mime="application/json; charset=utf-8"):
        body = json.dumps(data, allow_nan=False).encode() if isinstance(data, dict) else data
        self.send_response(code)
        for key, value in {
            "Content-Type": mime, "Content-Length": str(len(body)), "Cache-Control": "no-store",
            "Content-Security-Policy": CSP, "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
            "Cross-Origin-Resource-Policy": "same-origin",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            "Connection": "close",
        }.items():
            self.send_header(key, value)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, timeout):
            pass
    def valid_host(self):
        return self.headers.get_all("Host") == [self.server.host]
    def valid_session(self):
        if self.server.desktop_token is None:
            return True
        values = self.headers.get_all("X-SafeReport-Session", [])
        return len(values) == 1 and values[0].isascii() and hmac.compare_digest(values[0], self.server.desktop_token)
    def do_GET(self):
        if not self.valid_host() or self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.reply(403, {"error": "origin_rejected"})
        if self.path == "/api/status":
            if not self.valid_session():
                return self.reply(403, {"error": "session_rejected"})
            return self.reply(200, {"protocol": "safereport-local-v1", "ready": self.server.model is not None,
                                   "max_chars": MAX_CHARS, "writer_available": bool(self.server.writer and self.server.writer.available)})
        if self.path not in ASSETS:
            return self.reply(404, {"error": "not_found"})
        p = ROOT/ASSETS[self.path]
        mime = {".html":"text/html", ".css":"text/css", ".mjs":"text/javascript"}[p.suffix] + "; charset=utf-8"
        self.reply(200, p.read_bytes(), mime)
    def do_POST(self):
        if not self.valid_host() or self.headers.get_all("Origin") != [self.server.origin] or self.headers.get_all("X-SafeReport") != ["1"]:
            return self.reply(403, {"error": "origin_rejected"})
        if not self.valid_session():
            return self.reply(403, {"error": "session_rejected"})
        if self.path not in {"/api/ner","/api/draft"}:
            return self.reply(404, {"error": "not_found"})
        if self.headers.get("Transfer-Encoding") or self.headers.get_all("Content-Type") != ["application/json"]:
            return self.reply(415, {"error": "unsupported_body"})
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 6:
            return self.reply(400, {"error": "invalid_length"})
        n = int(lengths[0])
        if not 0 < n <= MAX_BODY:
            return self.reply(413, {"error": "input_limit"})
        if (self.path == "/api/ner" and self.server.model is None) or (self.path == "/api/draft" and not (self.server.writer and self.server.writer.available)):
            return self.reply(503, {"error": "model_unavailable"})
        try:
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict) or set(data) != ({"text","language"} if self.path=="/api/draft" else {"text"}) or not isinstance(data["text"], str) or (self.path=="/api/draft" and data["language"] not in ("en","fr","sw")):
                raise ValueError()
            data["text"].encode("utf-8")  # reject unpaired surrogates
        except (ValueError, UnicodeError, timeout, RecursionError):
            return self.reply(400, {"error": "invalid_body"})
        if len(data["text"]) > MAX_CHARS:
            return self.reply(413, {"error": "input_limit"})
        try:
            result = {"draft":self.server.writer.draft(data["text"],data["language"])} if self.path=="/api/draft" else self.server.model.infer(data["text"])
            self.reply(200, {"protocol": "safereport-local-v1", **result})
        except InputLimit:
            self.reply(413, {"error": "input_limit"})
        except Exception:
            self.reply(500, {"error": "inference_failed"})

def main():
    p = argparse.ArgumentParser(description=__doc__)
    model_args(p)
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--standard-only", action="store_true")
    p.add_argument("--desktop", action="store_true", help="Private launcher handshake; exits on parent pipe closure")
    a = p.parse_args()
    model = None
    if a.desktop:
        # Parent owns the stdin pipe. Exit even if the parent crashes or is force-quit.
        def watch_parent():
            try:
                while sys.stdin.buffer.read(1):
                    pass
            finally:
                os._exit(0)
        threading.Thread(target=watch_parent,daemon=True).start()
    if not a.standard_only:
        print("Checking and loading local model...", flush=True)
        try:
            model = LocalNER(a.model, a.manifest)
            print("Model ready.", flush=True)
        except Exception:
            print("Model unavailable: check runtime, model directory and manifest. Standard mode remains available.", flush=True)
    token = secrets.token_urlsafe(32) if a.desktop else None
    with Server(a.port, model, desktop_token=token,writer=LocalWriter()) as server:
        if a.desktop:
            print("SAFEREPORT_READY "+json.dumps({"port":server.server_port,"session":token,"ready":model is not None}),flush=True)
        else:
            print(f"Open {server.origin}/ (fictional data only; Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
