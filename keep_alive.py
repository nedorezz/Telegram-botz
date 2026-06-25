import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, *args):
        pass


def keep_alive():
    port_env = os.environ.get("PORT")
    if not port_env:
        print("[keep_alive] PORT not set — skipping HTTP server (dev mode)")
        return
    port = int(port_env)
    server = HTTPServer(("0.0.0.0", port), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    print(f"[keep_alive] HTTP server running on port {port}")
