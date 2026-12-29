# hookrelay

**Implementations:** [Rust](https://github.com/dtsar8/hookrelay-rust) · [Go](https://github.com/dtsar8/hookrelay-go) · [Python](https://github.com/dtsar8/hookrelay-python) · [Node.js](https://github.com/dtsar8/hookrelay-node) · [Java](https://github.com/dtsar8/hookrelay-java) · [PHP](https://github.com/dtsar8/hookrelay-php) · [C++](https://github.com/dtsar8/hookrelay-cpp)
**This README in:** [Deutsch](#deutsch) · [English](#english)

hookrelay is a cross-language study of a webhook delivery service — the same production-grade system built seven times, in Rust, Go, Python, Node.js, Java, PHP, and C++ (bench/edge scope, ADR 0003). Each implementation is fully operational: `docker compose up`, green CI, integration tests, contract tests verified against a live receiver (66/66 passed). The project answers a practical question: given identical requirements, how do six languages compare in code size, correctness, deployability, and developer experience?

The Go implementation emerged as the maintained flagship (single binary, highest weighted score 4.30); Rust is the reference. The six core implementations share the same delivery contract; the C++ implementation follows the same contract (ADR 0003): retries with exponential backoff, dead-letter queue with replay, HMAC-SHA256 signatures, SSE status stream, Prometheus metrics.

The name **hookrelay** was chosen by explicit criteria — see [`docs/NAMING.md`](docs/NAMING.md). The full weighted comparison is in [`docs/COMPARISON.md`](docs/COMPARISON.md).

```
hookrelay/
├── README.md                    ← you are here (multilingual hub)
├── docs/
│   ├── NAMING.md                ← why "hookrelay" (naming criteria)
│   ├── COMPARISON.md            ← theoretical comparison of implementations
│   ├── ROADMAP.md               ← 12-day delivery plan with acceptance criteria
│   ├── impl-quirks.md           ← cross-impl Docker env / field-name differences
│   ├── adr/                     ← architecture decision records (multi-tenant, gRPC)
│   └── demo/                    ← smoke demo script, cast, contract test transcript
├── rust/              ← implementation 1 (separate git repo, reference)
├── go/                ← implementation 2 (separate git repo, flagship)
├── python/            ← implementation 3 (separate git repo)
├── node/              ← implementation 4 (separate git repo)
├── java/              ← implementation 5 (separate git repo; parallel bench workspace)
├── php/               ← implementation 6 (separate git repo; parallel bench workspace)
└── cpp/               ← implementation 7 (separate git repo; bench/edge scope, ADR 0003)
```

---

## Deutsch

### Idee
Dieses Projekt untersucht, wie dieselbe produktionsreife Aufgabe in sieben Sprachen gelöst wird — und was sich dabei wirklich unterscheidet.

Webhook-Empfänger fallen aus, antworten mit 500 oder sind langsam — und naive Fire-and-forget-Zustellung verliert Ereignisse still. hookrelay nimmt ein Ereignis einmal entgegen und liefert es dann mit Retries und exponentiellem Backoff an registrierte Endpunkte; was trotzdem scheitert, landet in einer Dead-Letter-Queue (DLQ), aus der ein Betreiber die Zustellung wiederholen kann. Bestehende Lösungen sind solide, aber deutlich größer (Multi-Tenancy, SDKs, Extra-Infrastruktur).

### Ziele und Alternativen
Ziel: ein minimaler, lesbarer (~1–3k Zeilen pro Implementierung), selbst gehosteter Dienst — „Svix, aber in einem Rutsch lesbar". Analysierte Alternativen: **Svix** (Signaturschema, großzügiges Retry-Fenster), **Hook0** (DLQ als erstklassiges Konzept), **Spooled** (Queue nur in Postgres), **Convoy** (Funktionsumfang für Webhook-Infrastruktur), **Hookdeck Outpost** (vollständiges Feature-Inventar). Übernommen: HMAC-Schema `v1=<hmac(timestamp.body)>`, DLQ-First-Denken und Verzicht auf einen Broker — abgelehnt: Multi-Tenancy, SDKs, Redis/MQ und Per-Endpoint-Retry-Konfiguration als MVP-Umfang.

### Aufgabenbeschreibung
REST-API (`POST /events`, `POST /endpoints`), asynchrone Worker mit `FOR UPDATE SKIP LOCKED`, Retry 5s → 5m → 30m → 2h → 5h → 10h mit ±20 % Jitter (7 Versuche, dann DLQ), DLQ mit Replay/Purge, HMAC-SHA256-Signaturen (`X-Signature`, `X-Timestamp`), Idempotency-Key-Dedup, SSE-Status-Stream, Rate-Limiting pro Endpunkt, Prometheus-`/metrics`, optionale API-Key-Authentifizierung, SSRF-Schutz. Eine Implementierung = ein Deploy-Artefakt + Postgres (ein Binary für Rust/Go; Interpreter/Laufzeit für Python/Node); Start per `docker compose up`.

### Algorithmus
Ein Ereignis verzweigt sich in Zustellungen (Event × Endpoint). Ein Worker beansprucht atomar eine fällige Zustellung (`SKIP LOCKED`; nach Abstürzen hängende `in_flight`-Zustellungen > 5 min werden zurückgewonnen), prüft die URL erneut auf SSRF, wendet das Rate-Limit an (ohne einen Versuch zu verbrauchen), signiert die Payload (`HMAC(secret, "{timestamp}.{body}")`), sendet sie per POST und protokolliert den Versuch: 2xx → delivered; 408/429/5xx/Transport → Retry mit der nächsten Backoff-Stufe; andere 4xx → permanent in die DLQ. Zustellung ist at-least-once — Empfänger deduplizieren über die stabile `X-Event-Id`. DLQ-Replay setzt die Zustellung mit frischem Versuchsbudget zurück (Verlauf bleibt), Purge bricht sie ab.

### Theoretischer Vergleich (wer ist effektiver — und warum)
Eine gewichtete Bewertung nach den Projektzielen (Deployment-Einfachheit 20 %, Korrektheit 20 %, Entwicklungsgeschwindigkeit 15 %, Leistungsobergrenze 15 %, Speicher 10 %, Lesbarkeit 10 %, Ökosystem 10 %) ergibt **Go 4.30 > Rust 4.25 > Node.js 3.15 > Python 2.95** (vollständige Begründung in [`docs/COMPARISON.md`](docs/COMPARISON.md)). Für genau dieses Ziel gewinnt Go: ein Binary, flacher lesbarer Code, nahezu native Leistung bei I/O-gebundener Zustellung. Rust gewinnt, wo Fehlerkosten oder Last wachsen (Korrektheit, Leistungsobergrenze, Speicher). Python ist der schnellste Prototyp, erkauft sich aber eine Laufzeit-Dependency; Node.js ist stark, wenn das Team bereits in der JS-Welt lebt. Am tatsächlichen Code gemessen: Python/Node sind etwa halb so lang wie Rust, Go liegt dazwischen und bleibt ein einziges Binary.

---

## English

### Idea
This project examines how the same production-grade task is solved in seven languages — and what actually differs.

Webhook receivers fail — they go down, return 500, or are slow — and naive fire-and-forget delivery loses events silently. hookrelay accepts an event once, then delivers it to registered endpoints with retries and exponential backoff; whatever still fails lands in a dead-letter queue (DLQ) from where an operator can replay it. Existing solutions are solid but huge (much larger platforms, multi-tenancy, SDKs, extra infra).

### Goals and analogs
Goal: a minimal, readable (~1–3k lines per implementation), self-hosted service — "Svix, but you can read it in one sitting". Analogs studied: **Svix** (signature scheme, generous retry window), **Hook0** (DLQ as a first-class feature), **Spooled** (Postgres-only queue), **Convoy** (webhook infrastructure feature set), **Hookdeck Outpost** (full feature inventory). From them we took the HMAC scheme `v1=<hmac(timestamp.body)>`, DLQ-first thinking, and broker-less design — and rejected multi-tenancy, SDKs, Redis/MQ, and per-endpoint retry configuration as MVP scope.

### Task description
REST API (`POST /events`, `POST /endpoints`), async delivery workers claiming due rows with `FOR UPDATE SKIP LOCKED`, retry schedule 5s → 5m → 30m → 2h → 5h → 10h with ±20% jitter (7 attempts, then DLQ), DLQ with replay/purge, HMAC-SHA256 signatures (`X-Signature`, `X-Timestamp`), idempotency-key dedup, SSE status stream (`GET /events/:id/attempts`), per-endpoint rate limiting, Prometheus `/metrics`, optional API-key auth, SSRF protection. One deployable unit + Postgres per implementation (single binary for Rust/Go; interpreter/runtime for Python/Node); `docker compose up` to run.

### Algorithm
An event fans out to deliveries (event × endpoint). Each worker claims one due delivery atomically (`SKIP LOCKED`; rows stuck `in_flight` > 5 min are reclaimed after crashes), re-checks the URL for SSRF, applies the per-endpoint rate limit (without burning an attempt), signs the payload (`HMAC(secret, "{timestamp}.{body}")`), POSTs it, and records the attempt: 2xx → delivered; 408/429/5xx/transport → retry with the next backoff step; other 4xx → permanent, straight to DLQ. Delivery is at-least-once — receivers dedupe on the stable `X-Event-Id`. DLQ replay resets the delivery with a fresh attempt budget and keeps history; purge cancels it.

### Theoretical comparison (who is more effective, and why)
Weighted scoring against the project goals (deploy simplicity 20%, correctness 20%, dev speed 15%, performance ceiling 15%, memory 10%, readability 10%, ecosystem 10%) gives **Go 4.30 > Rust 4.25 > Node.js 3.15 > Python 2.95** (full justification in [`docs/COMPARISON.md`](docs/COMPARISON.md)). Go wins for *this* goal — single binary, flat readable code, near-native performance on I/O-bound delivery. Rust wins where the cost of errors or the load grows (correctness, performance ceiling, memory). Python is the fastest prototype but pays with runtime deploy; Node.js is strongest when the team already lives in JS. Measured on the actual code here: Python/Node are ~2× shorter than Rust, Go sits in between while staying a single binary.

---

## Demo

![smoke demo — PHP · Python · Node.js · Go, all delivered ✓](docs/demo/img/smoke-demo.svg)

Live terminal session against four running implementations (PHP · Python · Node.js · Go):
register endpoint → send event → worker delivers → HMAC verified at mock receiver.

Full cast: [`docs/demo/img/smoke-demo.cast`](docs/demo/img/smoke-demo.cast) (asciinema v2)  
Script: [`docs/demo/smoke_demo.sh`](docs/demo/smoke_demo.sh)  
Contract test transcript (66/66 PASS, all 6 impls): [`docs/demo/contract-transcript.md`](docs/demo/contract-transcript.md)

## Implementations

> Docker images built for all seven implementations; endpoint + event delivery verified in compose for the six core implementations, C++ measured on the shared bench harness (see [`docs/BENCHMARK.md`](docs/BENCHMARK.md)).

Java and PHP implementations were created in a parallel benchmarking workspace and added here as `java/` and `php/`; the theoretical scoring in [`docs/COMPARISON.md`](docs/COMPARISON.md) covers the original four (Rust/Go/Python/Node).

| Implementation | CI | Folder | App port (compose) | Tests |
|---|---|---|---:|---|
| **Go — flagship** | [![CI](https://github.com/dtsar8/hookrelay-go/actions/workflows/ci.yml/badge.svg)](https://github.com/dtsar8/hookrelay-go/actions/workflows/ci.yml) | [`go/`](https://github.com/dtsar8/hookrelay-go) | 8081 | 5 + 1 |
| Rust (reference) | [![CI](https://github.com/dtsar8/hookrelay-rust/actions/workflows/ci.yml/badge.svg)](https://github.com/dtsar8/hookrelay-rust/actions/workflows/ci.yml) | [`rust/`](https://github.com/dtsar8/hookrelay-rust) | 8080 | 7 unit + 1 integration |
| Python | [![CI](https://github.com/dtsar8/hookrelay-python/actions/workflows/ci.yml/badge.svg)](https://github.com/dtsar8/hookrelay-python/actions/workflows/ci.yml) | [`python/`](https://github.com/dtsar8/hookrelay-python) | 8082 | 5 + 1 |
| Node.js | [![CI](https://github.com/dtsar8/hookrelay-node/actions/workflows/ci.yml/badge.svg)](https://github.com/dtsar8/hookrelay-node/actions/workflows/ci.yml) | [`node/`](https://github.com/dtsar8/hookrelay-node) | 8083 | 5 + 1 |
| Java | [![CI](https://github.com/dtsar8/hookrelay-java/actions/workflows/ci.yml/badge.svg)](https://github.com/dtsar8/hookrelay-java/actions/workflows/ci.yml) | [`java/`](https://github.com/dtsar8/hookrelay-java) | 8080 | 5 test files |
| PHP | [![CI](https://github.com/dtsar8/hookrelay-php/actions/workflows/ci.yml/badge.svg)](https://github.com/dtsar8/hookrelay-php/actions/workflows/ci.yml) | [`php/`](https://github.com/dtsar8/hookrelay-php) | 18080 | 58 checks |
| C++ | [![CI](https://github.com/dtsar8/hookrelay-cpp/actions/workflows/ci.yml/badge.svg)](https://github.com/dtsar8/hookrelay-cpp/actions/workflows/ci.yml) | [`cpp/`](https://github.com/dtsar8/hookrelay-cpp) | 8084 | unit+contract 11/11 |

Go is the maintained flagship (single binary, shortest time-to-green CI); the other six stay as reference/comparison implementations with the same test and Docker-smoke guarantees.

Each implementation is its own git repository, grown stage by stage following the same SDLC (skeleton → domain → persistence/API → worker → tests/deploy). The original four (Rust/Go/Python/Node) share an identical database schema and HTTP contract; Java and PHP have related but distinct contracts (see their READMEs and [`docs/impl-quirks.md`](docs/impl-quirks.md)).
