# Implementation Quirks

Differences between implementations discovered during contract testing and local
Docker runs. All quirks are **behavioural equivalences** — the implementations
satisfy the same contract; they differ only in env var names or field names.

---

## 1. SSRF bypass env variable name

Each implementation has a flag to allow delivery to private/loopback addresses
(needed for local dev and Docker-based contract tests). The flag names differ:

| Implementation | Env var to allow private URLs |
|----------------|-------------------------------|
| Rust           | `ALLOW_PRIVATE_ENDPOINTS=1`   |
| Go             | `ALLOW_PRIVATE_ENDPOINTS=1`   |
| Python         | `ALLOW_PRIVATE_ENDPOINTS=1`   |
| Node.js        | `ALLOW_PRIVATE_ENDPOINTS=1`   |
| **Java**       | **`ALLOW_PRIVATE_URLS=true`** |
| PHP            | _(not applicable — SQLite mode; worker skips SSRF check)_ |

When running Java in Docker and the receiver lives on the host, set:

```bash
docker run ... \
  -e ALLOW_PRIVATE_URLS=true \
  --add-host=host.docker.internal:host-gateway \
  hookrelay-java:ct
```

Register the endpoint with `http://host.docker.internal:<port>` (not `localhost`).

---

## 2. Idempotency key: header vs body field

PHP, Python, Node.js, Go, and Rust read the idempotency key from the
`Idempotency-Key` HTTP header. Python also accepts it as a body field.

**Java** reads it exclusively from the **request body** as `idempotency_key`:

```json
POST /events
{
  "type": "order.created",
  "payload": { ... },
  "idempotency_key": "your-unique-key"
}
```

The `Idempotency-Key` header is silently ignored by Java.

The contract test (`docs/demo/contract/contract_test.py`) sends the key **both**
as header and body field so it works against all six implementations without
per-impl branching.

---

## 3. Idempotency replay response format

When the same key is submitted a second time, implementations signal the
duplicate differently:

| Implementation | HTTP status | Signal field |
|----------------|-------------|--------------|
| PHP            | 200         | `"duplicate": true` |
| Java           | 200         | `"deduplicated": true` |
| Python / Node.js / Go / Rust | 200 | same event `id` returned (no extra field) |

---

## 4. `POST /endpoints` response shape

PHP wraps the created endpoint in an envelope:

```json
{ "endpoint": { "id": "...", "url": "...", ... } }
```

All other implementations return a flat object:

```json
{ "id": "...", "url": "...", ... }
```

---

## 5. Event response delivery key

The list of delivery attempts inside a `POST /events` or `GET /events/:id`
response uses different key names:

| Implementation | Key name |
|----------------|----------|
| PHP            | `"attempts"` |
| Python / Node.js / Go / Java / Rust | `"deliveries"` |
