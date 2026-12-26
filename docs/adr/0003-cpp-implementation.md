# ADR 0003 — C++ implementation as a seventh, bench/edge-scoped implementation

**Status:** Accepted (scoped exception to the ROADMAP "no new implementations" rule)
**Date:** 2026-12

## Context

Six implementations exist (Rust, Go, Python, Node.js, Java, PHP). The ROADMAP puts "no new
implementations" out of scope, because each additional language multiplies maintenance of the
same contract. Two gaps remain open in the comparison:

1. The weighted scoring in `docs/COMPARISON.md` is theoretical for the performance ceiling
   criterion (15%): no measured deliveries/sec exist for any implementation, and no native
   compiled implementation besides Rust/Go has been measured under the shared harness.
2. No implementation targets the edge profile (single small binary, ARM64, low idle memory,
   storage without a separate Postgres process), which is the natural niche for a C++ variant.

## Decision

Add a seventh implementation in C++20 (`cpp/`, its own repository following the established
layout), scoped as follows:

- **Same contract as the core four** (Rust/Go/Python/Node.js): identical Postgres schema,
  identical retry schedule (5s → 5m → 30m → 2h → 5h → 10h, ±20% jitter, 7 attempts),
  identical HMAC-SHA256 scheme (`v1=<hmac(secret, "{timestamp}.{body}")>`), DLQ with
  replay/purge, idempotency-key dedup, SSE attempt stream, Prometheus `/metrics`.
- **Bench role:** measured on the shared harness in `bench/` (see `docs/BENCHMARK.md`)
  against the Go flagship and the Rust reference; results are recorded as measured facts,
  not inferred from language properties.
- **Edge role (separate, later stage):** an optional storage mode without Postgres
  (embedded SQLite/WAL) and an ARM64 build, evaluated on idle memory and binary size.
  The edge mode is not part of the contract comparison and must not change the Postgres-mode
  behaviour.
- **Flagship unchanged:** Go remains the maintained flagship regardless of bench outcome.
  The C++ implementation does not enter the flagship rotation; it is a reference/bench
  implementation like Rust, unless a future ADR decides otherwise.

## Consequences

- The ROADMAP "no new implementations" line is amended by this ADR; all other out-of-scope
  items stand.
- `docs/COMPARISON.md` gains a C++ column (theoretical scores first, measured facts after
  the bench run), following the same criteria and weights — no re-weighting to favour C++.
- The C++ implementation must pass the shared contract test (66 checks, live receiver)
  before any performance number is published.
- Microbenchmarks of the C++ core (domain logic only) are regression guards between C++
  versions, not cross-language evidence, and are labelled as such.
