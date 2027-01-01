"""Loopback-only same-origin application and local inference service."""
import argparse
import json
import pathlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from local_ner import LocalNER, InputLimit, MAX_CHARS, model_args
from socket import timeout

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = {"/": "index.html", "/index.html": "index.html", "/src/style.css": "src/style.css",
          **{"/"+p: p for p in ("src/app.mjs", "src/review.mjs", "src/workflow.mjs",
              "src/context-model.mjs", "src/local-ai.mjs", "advanced/hybrid.mjs", "advanced/combined-risk.mjs")}}
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'"
MAX_BODY = 65536

class Server(HTTPServer):
    def __init__(self, port, model=None):
        self.model = model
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
    def do_GET(self):
        if not self.valid_host() or self.headers.get("Sec-Fetch-Site") == "cross-site":
            return self.reply(403, {"error": "origin_rejected"})
        if self.path == "/api/status":
            return self.reply(200, {"protocol": "safereport-local-v1", "ready": self.server.model is not None,
                                   "max_chars": MAX_CHARS})
        if self.path not in ASSETS:
            return self.reply(404, {"error": "not_found"})
        p = ROOT/ASSETS[self.path]
        mime = {".html":"text/html", ".css":"text/css", ".mjs":"text/javascript"}[p.suffix] + "; charset=utf-8"
        self.reply(200, p.read_bytes(), mime)
    def do_POST(self):
        if not self.valid_host() or self.headers.get_all("Origin") != [self.server.origin] or self.headers.get_all("X-SafeReport") != ["1"]:
            return self.reply(403, {"error": "origin_rejected"})
        if self.path != "/api/ner":
            return self.reply(404, {"error": "not_found"})
        if self.headers.get("Transfer-Encoding") or self.headers.get_all("Content-Type") != ["application/json"]:
            return self.reply(415, {"error": "unsupported_body"})
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit() or len(lengths[0]) > 6:
            return self.reply(400, {"error": "invalid_length"})
        n = int(lengths[0])
        if not 0 < n <= MAX_BODY:
            return self.reply(413, {"error": "input_limit"})
        if self.server.model is None:
            return self.reply(503, {"error": "model_unavailable"})
        try:
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict) or set(data) != {"text"} or not isinstance(data["text"], str):
                raise ValueError()
            data["text"].encode("utf-8")  # reject unpaired surrogates
        except (ValueError, UnicodeError, timeout, RecursionError):
            return self.reply(400, {"error": "invalid_body"})
        if len(data["text"]) > MAX_CHARS:
            return self.reply(413, {"error": "input_limit"})
        try:
            result = self.server.model.infer(data["text"])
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
    a = p.parse_args()
    model = None
    if not a.standard_only:
        print("Checking and loading local model...", flush=True)
        try:
            model = LocalNER(a.model, a.manifest)
            print("Model ready.", flush=True)
        except Exception:
            print("Model unavailable: check runtime, model directory and manifest. Standard mode remains available.", flush=True)
    with Server(a.port, model) as server:
        print(f"Open {server.origin}/ (fictional data only; Ctrl+C to stop)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
