# Contract Test Transcript — Day 5

**Date:** 2026-12-17  
**Implementations tested:** PHP · Python · Node.js · Go  
**Result: 44/44 PASS ✓**

---

## Setup

| Service | Port | Backend |
|---------|------|---------|
| PHP     | 18081 | SQLite (pdo_sqlite) |
| Python  | 18082 | Postgres `ct_python` |
| Node.js | 18083 | Postgres `ct_node` |
| Go      | 18084 | Postgres `ct_go` (Docker, `hookrelay-go:ct`) |
| Mock receiver | 19090 | in-process Python HTTP server |
| Postgres | 54321 | `postgres:16-alpine` Docker container |

Go runs inside Docker with `--add-host=host.docker.internal:host-gateway`; endpoints are registered using `http://host.docker.internal:19090` so the container can reach the host mock receiver.

---

## Test Cases

| ID | Description |
|----|-------------|
| T1 | `POST /endpoints` → 201, returns id + secret |
| T2 | `POST /events` → 201, first delivery status = `pending` |
| T3 | Worker delivers to mock receiver with correct HMAC headers |
| T4 | `GET /events/:id` → delivery status becomes `delivered` |
| T5 | Repeat with same `Idempotency-Key` → no new delivery created |
| T6 | `GET /health` → 200 |

---

## Full Run Output

```
mock receiver on :19090

──────────────────────────────────────────────────────────────
  PHP  (http://localhost:18081)
──────────────────────────────────────────────────────────────
  ✓ T6 /health: HTTP 200
  ⊕ FORMAT NOTE: PHP: POST /endpoints wraps response in {"endpoint": {...}}
  ✓ T1 POST /endpoints: HTTP 201 id=75f55eb9
  ✓ T2 POST /events: HTTP 201 id=05d06e20
  ✓ T2 initial delivery=pending: status=pending
  ✓ T3 HMAC sig correct: sig_ok=True
  ✓ T3 X-Timestamp present: PASS
  ✓ T3 X-Signature present: PASS
  ✓ T3 X-Event-Id present: PASS
  ✓ T3 X-Event-Type=order.created: type=order.created
  ✓ T4 delivery status=delivered: PASS
  ⊕ FORMAT NOTE: PHP: idempotency → HTTP 200 + {"duplicate": true}
  ✓ T5 idempotency (no new delivery): HTTP 200

──────────────────────────────────────────────────────────────
  Python  (http://localhost:18082)
──────────────────────────────────────────────────────────────
  ✓ T6 /health: HTTP 200
  ⊕ FORMAT NOTE: Python: POST /endpoints returns flat {"id": ...}
  ✓ T1 POST /endpoints: HTTP 201 id=5361d2b0
  ✓ T2 POST /events: HTTP 201 id=0d2dd73d
  ✓ T2 initial delivery=pending: status=pending
  ✓ T3 HMAC sig correct: sig_ok=True
  ✓ T3 X-Timestamp present: PASS
  ✓ T3 X-Signature present: PASS
  ✓ T3 X-Event-Id present: PASS
  ✓ T3 X-Event-Type=order.created: type=order.created
  ✓ T4 delivery status=delivered: PASS
  ⊕ FORMAT NOTE: Python: idempotency → HTTP 200, same event id returned (no 'duplicate' field)
  ✓ T5 idempotency (no new delivery): HTTP 200

──────────────────────────────────────────────────────────────
  Node.js  (http://localhost:18083)
──────────────────────────────────────────────────────────────
  ✓ T6 /health: HTTP 200
  ⊕ FORMAT NOTE: Node.js: POST /endpoints returns flat {"id": ...}
  ✓ T1 POST /endpoints: HTTP 201 id=b093be7b
  ✓ T2 POST /events: HTTP 201 id=c34856b8
  ✓ T2 initial delivery=pending: status=pending
  ✓ T3 HMAC sig correct: sig_ok=True
  ✓ T3 X-Timestamp present: PASS
  ✓ T3 X-Signature present: PASS
  ✓ T3 X-Event-Id present: PASS
  ✓ T3 X-Event-Type=order.created: type=order.created
  ✓ T4 delivery status=delivered: PASS
  ⊕ FORMAT NOTE: Node.js: idempotency → HTTP 200, same event id returned (no 'duplicate' field)
  ✓ T5 idempotency (no new delivery): HTTP 200

──────────────────────────────────────────────────────────────
  Go  (http://localhost:18084)
──────────────────────────────────────────────────────────────
  ✓ T6 /health: HTTP 200
  ⊕ FORMAT NOTE: Go: POST /endpoints returns flat {"id": ...}
  ✓ T1 POST /endpoints: HTTP 201 id=01f2b887
  ✓ T2 POST /events: HTTP 201 id=3ace607d
  ✓ T2 initial delivery=pending: status=pending
  ✓ T3 HMAC sig correct: sig_ok=True
  ✓ T3 X-Timestamp present: PASS
  ✓ T3 X-Signature present: PASS
  ✓ T3 X-Event-Id present: PASS
  ✓ T3 X-Event-Type=order.created: type=order.created
  ✓ T4 delivery status=delivered: PASS
  ⊕ FORMAT NOTE: Go: idempotency → HTTP 200, same event id returned (no 'duplicate' field)
  ✓ T5 idempotency (no new delivery): HTTP 200
```

---

## Summary

```
  44/44 passed ✓ ALL PASS
```

---

## Format Divergences

These are documented observations, not failures. All implementations satisfy the
contract semantics; only response field names differ.

| Impl | Divergence |
|------|-----------|
| PHP | `POST /endpoints` wraps response in `{"endpoint": {...}}` |
| PHP | Idempotent replay returns `{"duplicate": true}` with HTTP 200 |
| Python / Node.js / Go | `POST /endpoints` returns flat `{"id": ...}` |
| Python / Node.js / Go | Idempotent replay returns the original event object (same id), HTTP 200, no `duplicate` field |
| PHP | Event response uses `"attempts"` key |
| Python / Node.js / Go | Event response uses `"deliveries"` key |

---

## Rust

Rust contract test was not run locally (no toolchain in test environment; build
takes 15–20 min via Docker). CI pipeline (`dtsar8/hookrelay-rust`) is green and
exercises the same endpoint surface via Docker Compose smoke test.
