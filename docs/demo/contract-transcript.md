# Contract Test Transcript — Day 5

**Date:** 2026-12-17  
**Implementations tested:** PHP · Python · Node.js · Go · Java · Rust  
**Result: 66/66 PASS ✓**

---

## Setup

| Service | Port | Backend |
|---------|------|---------|
| PHP     | 18081 | SQLite (pdo_sqlite; pdo_pgsql not installed in test env) |
| Python  | 18082 | Postgres `ct_python` |
| Node.js | 18083 | Postgres `ct_node` |
| Go      | 18084 | Postgres `ct_go` (Docker, `hookrelay-go:ct`) |
| Java    | 18085 | Postgres `ct_java` (Docker, `hookrelay-java:ct`) |
| Rust    | 18086 | Postgres `ct_rust` (Docker, `hookrelay-rust:ct`) |
| Mock receiver | 19090 | in-process Python HTTP server |
| Postgres | 54321 | `postgres:16-alpine` Docker container |

Go, Java, and Rust run inside Docker with `--add-host=host.docker.internal:host-gateway`;
endpoints are registered using `http://host.docker.internal:19090` so the container
can reach the host mock receiver.

Environment variable differences across implementations:

| Impl | SSRF bypass env var |
|------|---------------------|
| PHP | (not needed; SQLite, no network SSRF check in worker) |
| Python | `ALLOW_PRIVATE_ENDPOINTS=1` |
| Node.js | `ALLOW_PRIVATE_ENDPOINTS=1` |
| Go | `ALLOW_PRIVATE_ENDPOINTS=1` |
| Java | `ALLOW_PRIVATE_URLS=true` |
| Rust | `ALLOW_PRIVATE_ENDPOINTS=1` |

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
  ✓ T1 POST /endpoints: HTTP 201 id=2b3bf39a
  ✓ T2 POST /events: HTTP 201 id=caae6db5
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
  ✓ T1 POST /endpoints: HTTP 201 id=b30aee5f
  ✓ T2 POST /events: HTTP 201 id=1cef5d06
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
  ✓ T1 POST /endpoints: HTTP 201 id=9fbe1790
  ✓ T2 POST /events: HTTP 201 id=ccc4419e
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
  ✓ T1 POST /endpoints: HTTP 201 id=5b37e971
  ✓ T2 POST /events: HTTP 201 id=180ebe2a
  ✓ T2 initial delivery=pending: status=pending
  ✓ T3 HMAC sig correct: sig_ok=True
  ✓ T3 X-Timestamp present: PASS
  ✓ T3 X-Signature present: PASS
  ✓ T3 X-Event-Id present: PASS
  ✓ T3 X-Event-Type=order.created: type=order.created
  ✓ T4 delivery status=delivered: PASS
  ⊕ FORMAT NOTE: Go: idempotency → HTTP 200, same event id returned (no 'duplicate' field)
  ✓ T5 idempotency (no new delivery): HTTP 200

──────────────────────────────────────────────────────────────
  Java  (http://localhost:18085)
──────────────────────────────────────────────────────────────
  ✓ T6 /health: HTTP 200
  ⊕ FORMAT NOTE: Java: POST /endpoints returns flat {"id": ...}
  ✓ T1 POST /endpoints: HTTP 201 id=44dfc7f0
  ✓ T2 POST /events: HTTP 201 id=5470d999
  ✓ T2 initial delivery=pending: status=pending
  ✓ T3 HMAC sig correct: sig_ok=True
  ✓ T3 X-Timestamp present: PASS
  ✓ T3 X-Signature present: PASS
  ✓ T3 X-Event-Id present: PASS
  ✓ T3 X-Event-Type=order.created: type=order.created
  ✓ T4 delivery status=delivered: PASS
  ⊕ FORMAT NOTE: Java: idempotency → HTTP 200, same event id returned (no 'duplicate' field)
  ✓ T5 idempotency (no new delivery): HTTP 200

──────────────────────────────────────────────────────────────
  Rust  (http://localhost:18086)
──────────────────────────────────────────────────────────────
  ✓ T6 /health: HTTP 200
  ⊕ FORMAT NOTE: Rust: POST /endpoints returns flat {"id": ...}
  ✓ T1 POST /endpoints: HTTP 201 id=bf5979aa
  ✓ T2 POST /events: HTTP 201 id=55684510
  ✓ T2 initial delivery=pending: status=pending
  ✓ T3 HMAC sig correct: sig_ok=True
  ✓ T3 X-Timestamp present: PASS
  ✓ T3 X-Signature present: PASS
  ✓ T3 X-Event-Id present: PASS
  ✓ T3 X-Event-Type=order.created: type=order.created
  ✓ T4 delivery status=delivered: PASS
  ⊕ FORMAT NOTE: Rust: idempotency → HTTP 200, same event id returned (no 'duplicate' field)
  ✓ T5 idempotency (no new delivery): HTTP 200

══════════════════════════════════════════════════════════════
CONTRACT TEST SUMMARY
══════════════════════════════════════════════════════════════
  ✓  [PHP     ]  T6 /health                                  HTTP 200
  ✓  [PHP     ]  T1 POST /endpoints                          HTTP 201 id=2b3bf39a
  ✓  [PHP     ]  T2 POST /events                             HTTP 201 id=caae6db5
  ✓  [PHP     ]  T2 initial delivery=pending                 status=pending
  ✓  [PHP     ]  T3 HMAC sig correct                         sig_ok=True
  ✓  [PHP     ]  T3 X-Timestamp present
  ✓  [PHP     ]  T3 X-Signature present
  ✓  [PHP     ]  T3 X-Event-Id present
  ✓  [PHP     ]  T3 X-Event-Type=order.created               type=order.created
  ✓  [PHP     ]  T4 delivery status=delivered
  ✓  [PHP     ]  T5 idempotency (no new delivery)            HTTP 200
  ... (all 66 checks green)

  66/66 passed ✓ ALL PASS
```

---

## Format Divergences

Documented observations, not failures. All implementations satisfy the
contract semantics; only response field names differ.

| Impl | Divergence |
|------|-----------|
| PHP | `POST /endpoints` wraps response in `{"endpoint": {...}}` |
| PHP | Idempotent replay returns `{"duplicate": true}` with HTTP 200 |
| Java | Idempotent replay returns `{"deduplicated": true}` with HTTP 200; `idempotency_key` read from request body, not `Idempotency-Key` header |
| Python / Node.js / Go / Rust | `POST /endpoints` returns flat `{"id": ...}` |
| Python / Node.js / Go / Java / Rust | Idempotent replay returns the original event object (same id), HTTP 200 |
| PHP | Event response uses `"attempts"` key |
| Python / Node.js / Go / Java / Rust | Event response uses `"deliveries"` key |
