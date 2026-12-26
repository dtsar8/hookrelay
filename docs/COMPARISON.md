# Implementation Comparison: which language is most effective and why

All four core implementations (`rust/`, `go/`, `python/`, `node/`) solve the same problem; `java/` and `php/` were added later from a parallel benchmark workspace and are not included in the weighted scoring below. `cpp/` was added later still as a seventh, bench/edge-scoped implementation under ADR 0003 (a scoped exception to the ROADMAP "no new implementations" rule) and is scored below with the same criteria and weights, without re-weighting:
accept events, fan-out to endpoints, deliver with HMAC signatures, retry 5s→…→10h with jitter, DLQ with replay/purge, SSE status, metrics. The only difference is language and runtime. Question: **which implementation is theoretically most effective for the project's stated goals** — self-hosted, one-command deploy, readable code (≤ ~3k lines), correct delivery without data loss.

## Criteria and weights (derived from project goals, not trends)

| Criterion | Weight | Rationale |
|---|---:|---|
| Deploy: single binary, zero runtime dependency for the user | 20% | Direct goal: "One binary + Postgres", `docker compose up` |
| Correctness: types, error handling, absence of data races | 20% | Lost or duplicated events are the domain's primary risk |
| Development speed to MVP | 15% | Evening/spare-time project; developer time is limited |
| Performance ceiling (deliveries/sec, latency) | 15% | Worker is I/O-bound, but ceiling matters under load |
| Memory at light load (idle) | 10% | Self-hosted often runs on a small VPS |
| Readability at ~1–2k lines | 10% | Project niche: "can be read in an evening" |
| Ecosystem and market (hiring, libraries) | 10% | Long-term maintainability |

Why readability is only 10% when the niche is "readable minimum": readability here is a consequence of small footprint and simple deploy, not a separate property; weights prioritise deploy and correctness, without which readability has no value.

## Scores (1–5) with justification

| Criterion | Rust | Go | Python | Node.js | C++ |
|---|---|---|---|---|---|
| Deploy (20%) | **5** — static binary, musl/glibc, zero runtime deps | **5** — single binary with embedded runtime, no CGO needed | **2** — requires interpreter + psycopg (binary wheel), heavier Docker image | **3** — requires Node + `node_modules`; no binary | **4** — single binary plus runtime libraries (libssl/libpq/libcurl); 87.8MB image |
| Correctness (20%) | **5** — borrow checker, typed states, exhaustive match | **4** — static typing, but errors as values, nil traps | **2** — dynamic: type errors surface at runtime | **2** — JS dynamic (TypeScript would be 3) | **4** — typed states and tested pure domain core, but manual memory/error handling without a borrow checker |
| Development to MVP (15%) | **2** — borrow checker and async ecosystem slow the first version | **4** — simple language, goroutines without pain | **5** — fastest path to working code | **4** — fast start, async built-in | **2** — C++ build/link surface and manual resource handling slow the first version |
| Performance ceiling (15%) | **5** — native code, worker pool without GC pauses | **4** — native code, GC pauses negligible on I/O load | **2** — interpreter, GIL; workers are OS threads, slow | **3** — event loop strong on I/O, but CPU work (HMAC/json) blocks the thread | **5** — native code, worker threads without GC pauses; measured ingest trails Go today (see BENCHMARK.md), ceiling score is theoretical |
| Memory idle (10%) | **5** — single-digit MB | **4** — tens of MB (Go runtime) | **2** — interpreter + libraries: tens to hundreds MB | **3** — V8: tens of MB | **5** — native binary, no runtime heap beyond the worker pool and connection pool |
| Readability (10%) | **3** — traits/lifetimes add noise at small scale | **5** — flat procedural style ideal for ~1.5k lines | **4** — concise, but dynamic typing hides data shapes | **3** — async/await readable, but JS dynamics obscure data types | **3** — headers split interface from implementation; at ~2.5k lines the surface is wider than Go's |
| Ecosystem/market (10%) | **4** — growing, already rich (axum/sqlx) | **4** — server-side standard, easy to hire | **5** — largest community | **5** — largest community | **4** — large native ecosystem (OpenSSL/libpq/libcurl), smaller pool for this service shape |

## Weighted totals

| Language | Calculation (weight × score) | Total /500 | Avg score |
|---|---|---:|---:|
| **Go** | 100+80+60+60+40+50+40 | **430** | **4.30** |
| **Rust** | 100+100+30+75+50+30+40 | **425** | **4.25** |
| C++ | 80+80+30+75+50+30+40 | 385 | 3.85 |
| Node.js | 60+40+60+45+30+30+50 | 315 | 3.15 |
| Python | 40+40+75+30+20+40+50 | 295 | 2.95 |

## Verdict

**Theoretically most effective for the stated goal: Go (4.30), narrowly ahead of Rust (4.25).** Rationale: given the weight on "deploy" and "readability", Go scores the maximum for a single binary and flat code, while its performance on I/O-bound load (webhook delivery is mostly waiting on the network) trails Rust negligibly. Rust wins where the cost of a mistake is higher: correctness and ceiling. Sensitivity analysis: doubling the weight on "performance ceiling" (10k+ deliveries/sec) would flip the result to Rust; doubling "development speed", Python (370) still doesn't beat Node (375) or Go (490). Python is best for prototyping and internal tooling; Node.js is the right choice when the team is already in the JS ecosystem.

## Measured facts from actual implementations (confirmation, not theory)

| Metric | Rust | Go | Python | Node.js | C++ |
|---|---:|---:|---:|---:|---|
| Lines of code (excluding tests) | 2018* | 1581 | 1087 | 1074 | 2503† |
| Tests | 7 unit + 1 integration | 5 + 1 | 5 + 1 | 5 + 1 | domain+url_validation unit, contract 11/11 |
| Deploy artifact | single binary | single binary | interpreter + dependencies | runtime + `node_modules` | single binary + runtime libs, 87.8MB image |

\* In `rust/src` unit tests live inside modules: 2137 lines with tests, 2018 without.

† C++ counted with `wc -l` over `src/` and `include/` in the `cpp/` repository (tests excluded): 2503 lines, including the generated `src/migrations_data.hpp` (90 lines). Adding the C++ column does not change the verdict: Go (430) and Rust (425) still lead, C++ scores 385/500 (3.85).

The measurement confirms the theory: Python/Node are written in ~half the lines of Rust, but pay with runtime at deploy time; Go sits between them in volume while remaining a single binary — which is exactly why it leads in the weighted score.
