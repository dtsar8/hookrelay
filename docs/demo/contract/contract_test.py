#!/usr/bin/env python3
"""Contract test: runs the same scenario against each hookrelay implementation.

Tests:
  T1  POST /endpoints  → 201, returns id + secret
  T2  POST /events     → 201, first delivery status == pending
  T3  Worker delivers to mock receiver with correct HMAC headers
  T4  GET /events/:id  → delivery status becomes delivered
  T5  Idempotency: same idempotency_key → same event id returned, no new delivery
  T6  GET /health      → 200

Format divergences captured (not failures):
  - PHP wraps endpoint in {"endpoint": {...}}, Python/Node return flat {"id": ...}
  - PHP uses "attempts" key in event response, Python/Node use "deliveries"
  - PHP returns {"duplicate": true} on idempotent replay, Python/Node return same event id
"""
import hashlib, hmac as _hmac, http.server, json, sys, threading, time, urllib.error, urllib.request

# ── mock receiver ──────────────────────────────────────────────────────────────
hits: list[dict] = []
lock = threading.Lock()
_secret = ""

class _Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        ts, sig = self.headers.get("X-Timestamp",""), self.headers.get("X-Signature","")
        expected = "v1=" + _hmac.new(_secret.encode(), f"{ts}.".encode()+body, hashlib.sha256).hexdigest()
        with lock:
            hits.append({
                "sig_ok": expected == sig,
                "event_id": self.headers.get("X-Event-Id",""),
                "event_type": self.headers.get("X-Event-Type",""),
                "attempt_number": self.headers.get("X-Attempt-Number","1"),
                "has_ts": bool(ts), "has_sig": bool(sig),
                "has_event_id": bool(self.headers.get("X-Event-Id")),
            })
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def do_DELETE(self):
        with lock: hits.clear()
        self.send_response(204); self.end_headers()

def _start_receiver(port: int, secret: str):
    global _secret
    _secret = secret
    srv = http.server.HTTPServer(("", port), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

# ── http helpers ───────────────────────────────────────────────────────────────
def _req(method, url, body=None, headers=None):
    data = json.dumps(body).encode() if body else None
    h = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

def _get(url): return _req("GET", url)
def _post(url, body=None, headers=None): return _req("POST", url, body, headers)
def _delete_receiver(port):
    try: urllib.request.urlopen(urllib.request.Request(f"http://localhost:{port}", method="DELETE"), timeout=5)
    except: pass

# ── format helpers (handle PHP vs Python/Node differences) ─────────────────────
def _ep_id(body):
    """POST /endpoints: PHP wraps in body["endpoint"]["id"], others flat body["id"]."""
    ep = body.get("endpoint") or body
    return ep.get("id", "")

def _event_id(body):
    """POST /events: flat id in both formats."""
    return (body.get("event") or body).get("id", "")

def _first_delivery_status(body):
    """POST /events: PHP uses 'attempts', Python/Node use 'deliveries'."""
    for key in ("attempts", "deliveries"):
        lst = body.get(key, [])
        if lst:
            return lst[0].get("status", "?")
    return "?"

def _get_delivery_statuses(base, ev_id):
    """GET /events/:id → list of statuses from attempts or deliveries."""
    try:
        _, b = _get(f"{base}/events/{ev_id}")
        for key in ("attempts", "deliveries"):
            lst = b.get(key, [])
            if lst:
                return [a.get("status","") for a in lst]
        return []
    except:
        return []

def _is_idempotent(first_ev_id, body2, status2):
    """Idempotency: PHP→duplicate=true; Java→deduplicated=true; Python/Node/Go→same event id."""
    if body2.get("duplicate") is True:
        return True  # PHP style
    if body2.get("deduplicated") is True:
        return True  # Java style
    return _event_id(body2) == first_ev_id  # Python/Node/Go style

# ── wait helpers ───────────────────────────────────────────────────────────────
def _wait(fn, timeout=15, interval=0.5):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if fn(): return True
        time.sleep(interval)
    return False

# ── result reporting ───────────────────────────────────────────────────────────
results: list[tuple] = []
divergences: list[str] = []

def _check(impl, name, ok, note=""):
    mark = "PASS" if ok else "FAIL"
    results.append((impl, name, mark, note))
    sym = "✓" if ok else "✗"
    print(f"  {sym} {name}: {note or mark}")

def _note(msg):
    divergences.append(msg)
    print(f"  ⊕ FORMAT NOTE: {msg}")

# ── single implementation run ──────────────────────────────────────────────────
def run_impl(name: str, base: str, receiver_port: int, receiver_secret: str, receiver_host: str = "localhost"):
    print(f"\n{'─'*62}")
    print(f"  {name}  ({base})")
    print(f"{'─'*62}")

    # T6 health
    try:
        st, _ = _get(f"{base}/health")
        _check(name, "T6 /health", st == 200, f"HTTP {st}")
    except Exception as e:
        _check(name, "T6 /health", False, str(e))
        print("  → service unreachable, skipping remaining tests")
        for t in ["T1 POST /endpoints","T2 POST /events","T3 HMAC delivery","T4 delivered status","T5 idempotency"]:
            _check(name, t, False, "service not reachable")
        return

    # T1 register endpoint — clear receiver first
    _delete_receiver(receiver_port)
    with lock: hits.clear()
    st, body = _post(f"{base}/endpoints", {
        "url": f"http://{receiver_host}:{receiver_port}",
        "secret": receiver_secret,
    })
    ep_id = _ep_id(body)
    if "endpoint" in body:
        _note(f"{name}: POST /endpoints wraps response in {{\"endpoint\": {{...}}}}")
    else:
        _note(f"{name}: POST /endpoints returns flat {{\"id\": ...}}")
    _check(name, "T1 POST /endpoints", st == 201 and bool(ep_id),
           f"HTTP {st} id={ep_id[:8] if ep_id else '?'}")

    # T2 send event — unique key per run so it's always a fresh event
    # Key sent both as header (PHP/Python/Node/Go) and body field (Java)
    run_ts = int(time.time())
    idem_key = f"contract-{name.lower().replace('.','')}-{run_ts}"
    st, body = _post(f"{base}/events",
        {"type": "order.created", "payload": {"item": 1}, "idempotency_key": idem_key},
        {"Idempotency-Key": idem_key},
    )
    ev_id = _event_id(body)
    first_status = _first_delivery_status(body)
    _check(name, "T2 POST /events", st == 201 and bool(ev_id),
           f"HTTP {st} id={ev_id[:8] if ev_id else '?'}")
    _check(name, "T2 initial delivery=pending", first_status == "pending",
           f"status={first_status}")

    # T3 wait for delivery matching our event id
    def _new_hit():
        with lock:
            return any(h["event_id"] == ev_id for h in hits) if ev_id else len(hits) > 0
    delivered_to_receiver = _wait(_new_hit, timeout=20)
    if delivered_to_receiver:
        with lock:
            h = next((x for x in hits if x["event_id"] == ev_id), hits[0] if hits else {})
        _check(name, "T3 HMAC sig correct",   h.get("sig_ok",False),   f"sig_ok={h.get('sig_ok')}")
        _check(name, "T3 X-Timestamp present", h.get("has_ts",False),   "")
        _check(name, "T3 X-Signature present", h.get("has_sig",False),  "")
        _check(name, "T3 X-Event-Id present",  h.get("has_event_id",False), "")
        _check(name, "T3 X-Event-Type=order.created", h.get("event_type")=="order.created",
               f"type={h.get('event_type')}")
    else:
        for t in ["T3 HMAC sig correct","T3 X-Timestamp present","T3 X-Signature present",
                  "T3 X-Event-Id present","T3 X-Event-Type=order.created"]:
            _check(name, t, False, "no delivery in 20 s")

    # T4 status = delivered (via GET /events/:id)
    def _check_delivered():
        statuses = _get_delivery_statuses(base, ev_id)
        return "delivered" in statuses
    ok4 = _wait(_check_delivered, timeout=15) if ev_id else False
    _check(name, "T4 delivery status=delivered", ok4, "")

    # T5 idempotency — same key in both header and body for cross-impl compat
    st2, body2 = _post(f"{base}/events",
        {"type": "order.created", "payload": {"item": 1}, "idempotency_key": idem_key},
        {"Idempotency-Key": idem_key},
    )
    idem_ok = _is_idempotent(ev_id, body2, st2)
    if body2.get("duplicate") is True:
        _note(f"{name}: idempotency → HTTP {st2} + {{\"duplicate\": true}}")
    else:
        returned_id = _event_id(body2)
        _note(f"{name}: idempotency → HTTP {st2}, same event id returned (no 'duplicate' field)")
    _check(name, "T5 idempotency (no new delivery)", idem_ok,
           f"HTTP {st2}")

    _delete_receiver(receiver_port)

# ── main ───────────────────────────────────────────────────────────────────────
RECEIVER_PORT   = 19090
RECEIVER_SECRET = "contract-test-secret-123"

def main():
    _start_receiver(RECEIVER_PORT, RECEIVER_SECRET)
    print(f"mock receiver on :{RECEIVER_PORT}")

    impls = []
    for arg in sys.argv[1:]:
        # Format: Name=http://base[:port]  or  Name=http://base[:port]+receiver_host
        name, rest = arg.split("=", 1)
        if "+" in rest:
            base, recv_host = rest.rsplit("+", 1)
        else:
            base, recv_host = rest, "localhost"
        impls.append((name, base, recv_host))

    if not impls:
        print("Usage: contract_test.py PHP=http://localhost:18081 Go=http://localhost:18084+host.docker.internal")
        sys.exit(1)

    for name, base, recv_host in impls:
        run_impl(name, base, RECEIVER_PORT, RECEIVER_SECRET, recv_host)

    # ── summary ────────────────────────────────────────────────────────────────
    print(f"\n{'═'*62}")
    print("CONTRACT TEST SUMMARY")
    print(f"{'═'*62}")
    total = len(results)
    passed = sum(1 for _,_,m,_ in results if m=="PASS")
    failed = sum(1 for _,_,m,_ in results if m=="FAIL")
    for impl, test, mark, note in results:
        sym = "✓" if mark == "PASS" else "✗"
        print(f"  {sym}  [{impl:8s}]  {test:42s}  {note}")

    if divergences:
        print(f"\n{'─'*62}")
        print("FORMAT DIVERGENCES (behaviours match, field names differ):")
        seen = set()
        for d in divergences:
            if d not in seen:
                print(f"  ⊕  {d}")
                seen.add(d)

    print(f"\n  {passed}/{total} passed", "✓ ALL PASS" if failed==0 else f"✗ {failed} FAILED")
    return 0 if failed == 0 else 1

if __name__ == "__main__":
    sys.exit(main())
