"""Same-origin JSON API and static frontend, for single-instance MVP evaluation."""
import argparse
import hmac
import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from .modules.verification import VerificationService

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/styles.css": ("styles.css", "text/css; charset=utf-8")}
MAX_BODY = 8192

class ApiError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message

def create_server(host, port, db_path, admin_token):
    if not isinstance(admin_token, str) or len(admin_token) < 32 or not admin_token.isascii() or not admin_token.isprintable() or " " in admin_token:
        raise ValueError("Set COMMERCEFLOW_ADMIN_TOKEN to a random printable ASCII token of at least 32 characters, without spaces.")
    service = VerificationService(db_path)

    class Handler(BaseHTTPRequestHandler):
        server_version = "CommerceFlow"
        sys_version = ""
        def setup(self):
            super().setup()
            self.connection.settimeout(15)
        def log_message(self, *_):
            # Avoid leaking request URLs or verification material into logs.
            pass
        def respond(self, status, content, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(content)
        def reply(self, status, payload):
            self.respond(status, json.dumps(payload).encode(), "application/json; charset=utf-8")
        def admin(self):
            provided = self.headers.get("Authorization", "")
            expected = "Bearer " + admin_token
            if not hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8")):
                raise ApiError(401, "Admin authorization required.")
        def body(self):
            if self.headers.get_content_type() != "application/json":
                raise ApiError(415, "Send an application/json body.")
            try:
                size = int(self.headers.get("Content-Length", ""))
            except ValueError:
                raise ApiError(400, "Valid Content-Length required.")
            if size < 1 or size > MAX_BODY:
                raise ApiError(413, "Invalid request size.")
            try:
                data = json.loads(self.rfile.read(size))
            except (ValueError, UnicodeError):
                raise ApiError(400, "Invalid JSON.")
            if not isinstance(data, dict):
                raise ApiError(400, "Send a JSON object.")
            return data
        def route(self, method):
            path = urlsplit(self.path).path
            try:
                if method == "GET" and path in STATIC:
                    filename, mime = STATIC[path]
                    self.respond(200, (FRONTEND / filename).read_bytes(), mime)
                elif method == "GET" and path == "/api/v1/health":
                    self.reply(200, {"status": "ok"})
                elif method == "POST" and path == "/api/v1/verify":
                    self.reply(200, service.verify(self.body().get("code")))
                elif method == "POST" and path == "/api/v1/admin/batches":
                    self.admin()
                    data = self.body()
                    self.reply(201, service.issue(data.get("product"), data.get("reference"), data.get("quantity")))
                elif method == "GET" and path == "/api/v1/admin/summary":
                    self.admin()
                    self.reply(200, service.summary())
                else:
                    raise ApiError(404, "Route not found.")
            except ApiError as exc:
                self.reply(exc.status, {"error": exc.message})
            except ValueError as exc:
                self.reply(400, {"error": str(exc)})
            except sqlite3.Error:
                self.reply(503, {"error": "Database unavailable. Try again later."})
        def do_GET(self):
            self.route("GET")
        def do_POST(self):
            self.route("POST")

    return ThreadingHTTPServer((host, port), Handler)

def main():
    parser = argparse.ArgumentParser(description="Run the CommerceFlow local MVP")
    parser.add_argument("--host", default=os.getenv("COMMERCEFLOW_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("COMMERCEFLOW_PORT", "8000")))
    parser.add_argument("--db", default=os.getenv("COMMERCEFLOW_DB", "data/commerceflow.sqlite3"))
    args = parser.parse_args()
    try:
        server = create_server(args.host, args.port, args.db, os.getenv("COMMERCEFLOW_ADMIN_TOKEN", ""))
    except ValueError as exc:
        parser.error(str(exc))
    print(f"CommerceFlow listening at http://{args.host}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
