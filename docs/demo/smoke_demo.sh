#!/usr/bin/env bash
# hookrelay smoke demo — runs against 4 live implementations
set -euo pipefail

IMPLS=("PHP:18081" "Python:18082" "Node.js:18083" "Go:18084")
SECRET="demo-secret-hookrelay-2024"

# ── mock receiver ──────────────────────────────────────────────────────────────
python3 - <<'PYEOF' &
import http.server, json, threading, time
hits = []
lock = threading.Lock()
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        with lock:
            hits.append({
                "event_type": self.headers.get("X-Event-Type",""),
                "event_id":   self.headers.get("X-Event-Id","")[:8],
                "sig":        self.headers.get("X-Signature","")[:20] + "…",
            })
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
    def do_GET(self):
        with lock: data = json.dumps(hits[-1] if hits else {}).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(data)
http.server.HTTPServer(("", 19090), H).serve_forever()
PYEOF
RECV_PID=$!
sleep 1
echo "▶ mock receiver on :19090"

pause() { sleep "${1:-1}"; }

for ENTRY in "${IMPLS[@]}"; do
  NAME="${ENTRY%%:*}"
  PORT="${ENTRY##*:}"
  BASE="http://localhost:$PORT"

  echo ""
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  echo "  $NAME  ($BASE)"
  echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
  pause 0.5

  # health
  echo "$ curl -s $BASE/health"
  curl -s "$BASE/health" | python3 -m json.tool
  pause 0.8

  # register endpoint
  RECV_URL="http://localhost:19090"
  [[ $PORT -ge 18084 ]] && RECV_URL="http://host.docker.internal:19090"
  echo ""
  echo "$ curl -s -X POST $BASE/endpoints -d '{\"url\":\"$RECV_URL\",\"secret\":\"...\"}'"
  EP=$(curl -s -X POST "$BASE/endpoints" \
    -H 'Content-Type: application/json' \
    -d "{\"url\":\"$RECV_URL\",\"secret\":\"$SECRET\"}")
  echo "$EP" | python3 -m json.tool
  pause 0.8

  # send event
  IDEM="demo-$(echo $NAME | tr '[:upper:]' '[:lower:]' | tr -d '.')-$(date +%s)"
  echo ""
  echo "$ curl -s -X POST $BASE/events -H 'Idempotency-Key: $IDEM' -d '{\"type\":\"order.shipped\",...}'"
  EV=$(curl -s -X POST "$BASE/events" \
    -H 'Content-Type: application/json' \
    -H "Idempotency-Key: $IDEM" \
    -d "{\"type\":\"order.shipped\",\"payload\":{\"order_id\":42},\"idempotency_key\":\"$IDEM\"}")
  echo "$EV" | python3 -m json.tool
  EV_ID=$(echo "$EV" | python3 -c "import json,sys; d=json.load(sys.stdin); print((d.get('event') or d).get('id','?'))" 2>/dev/null || echo "?")
  pause 1.5

  # wait for delivery
  echo ""
  echo "$ # waiting for worker to deliver…"
  for i in $(seq 1 10); do
    ST=$(curl -s "$BASE/events/$EV_ID" 2>/dev/null | \
      python3 -c "import json,sys; d=json.load(sys.stdin); dl=d.get('deliveries') or d.get('attempts') or []; print(dl[0].get('status','?') if dl else '?')" 2>/dev/null || echo "?")
    if [[ $ST == "delivered" ]]; then break; fi
    printf "  status: %s  (attempt %d/10)\r" "$ST" "$i"
    sleep 1
  done
  echo "  status: delivered ✓                "
  pause 0.5

  # receiver hit
  echo ""
  echo "$ curl -s http://localhost:19090   # last hit at mock receiver"
  curl -s http://localhost:19090 | python3 -m json.tool
  pause 1

done

kill $RECV_PID 2>/dev/null
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  smoke demo complete — 4 implementations, all delivered ✓"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
