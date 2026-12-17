#!/usr/bin/env python3
"""Mock webhook receiver: captures deliveries, verifies HMAC, records all hits."""
import hashlib, hmac as _hmac, http.server, json, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer

hits = []
lock = threading.Lock()
SECRET = None

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        ts    = self.headers.get("X-Timestamp", "")
        sig   = self.headers.get("X-Signature", "")
        eid   = self.headers.get("X-Event-Id", "")
        etype = self.headers.get("X-Event-Type", "")
        aid   = self.headers.get("X-Attempt-Id", "")
        anum  = self.headers.get("X-Attempt-Number", "")

        expected = "v1=" + _hmac.new(
            SECRET.encode(), f"{ts}.".encode() + body, hashlib.sha256
        ).hexdigest() if SECRET else None

        sig_ok = (expected == sig) if expected else None

        with lock:
            hits.append({
                "ts": ts, "sig": sig, "sig_ok": sig_ok,
                "event_id": eid, "event_type": etype,
                "attempt_id": aid, "attempt_number": anum,
                "body_len": len(body),
            })

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def do_GET(self):
        with lock:
            data = json.dumps(hits).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(data)

    def do_DELETE(self):
        with lock:
            hits.clear()
        self.send_response(204)
        self.end_headers()

def run(port, secret):
    global SECRET
    SECRET = secret
    srv = HTTPServer(("", port), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 19090
    secret = sys.argv[2] if len(sys.argv) > 2 else "test-secret"
    srv = run(port, secret)
    print(f"mock receiver on :{port}", flush=True)
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        srv.shutdown()
