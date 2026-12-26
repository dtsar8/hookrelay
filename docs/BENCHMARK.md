# Benchmark protocol — measuring implementations on one harness

Status: protocol defined (ADR 0003); first results recorded 2026-12-26 (scenario 1
for Go and Cpp, Cpp DLQ scenario). Numbers must not be
pre-filled from expectations — a row appears only after a run on the recorded hardware.

## Why a shared harness

End-to-end delivery latency is dominated by Postgres and by the receiving endpoint, not by
implementation language. Comparing implementations therefore requires one mock receiver,
one payload shape, one load generator, and identical retry configuration for every run.
Cross-language microbenchmarks of extracted code are not comparable (the core four keep
their queue in SQL) and are excluded from cross-language claims.

## Harness (`bench/`)

| Component | File | Notes |
|---|---|---|
| Mock receiver | `bench/mock_receiver.py` | Modes: `ok` (200), `fail` (500), `slow` (configurable delay); records hits per event id |
| Load generator | `bench/loadgen.py` | Stdlib only; concurrent `POST /events`; emits JSON summary |
| Runner | `bench/run_bench.sh` | One scenario per invocation; writes JSON + resource snapshot |

The receiver reuses the HMAC verification scheme of the contract test
(`docs/demo/contract/mock_receiver.py`); it additionally supports failure modes.

## Scenarios

| # | Scenario | Measures |
|---|---|---|
| 1 | Ingest: N events/sec offered load, receiver `ok` | accepted/sec, p50/p95/p99 ingest latency, error rate |
| 2 | Drain: queue pre-filled, receiver `ok` | deliveries/sec until empty, worker CPU |
| 3 | DLQ path: receiver `fail` | time to DLQ under a scaled retry schedule (see below), attempts recorded |
| 4 | Replay: DLQ pre-filled, receiver switched to `ok` | replayed/sec, time to `delivered` |
| 5 | Crash: `kill -9` of the app container mid-run (scenario 1) | lost events (accepted − delivered − in-DB), duplicates at receiver beyond at-least-once tolerance, recovery time |
| 6 | Footprint (no load) | idle RSS, image/binary size, cold-start time to `/health` |

Payload sizes: 1 KB and 10 KB JSON bodies. Concurrency levels per scenario are recorded
in each result row.

## Retry-schedule scaling for scenario 3

The production schedule (5s → 10h) cannot be executed in a bench run. Implementations
that support a schedule override accept a scale factor through their documented
configuration variable; the factor used is recorded in the result row. Scenario 3 results
are valid only under the recorded factor and must not be extrapolated to the production
schedule. Implementations without an override are marked `n/a` for scenario 3 rather than
modified ad hoc.

## Reporting rules

- Hardware, OS, container runtime, commit of each implementation, payload size and
  concurrency are recorded with every result set.
- Each scenario runs at least 3 times after one warm-up run; the median is reported.
- CPU/RAM are taken from the container metrics endpoint (`docker stats` snapshot in
  `run_bench.sh`), idle RSS from scenario 6.
- Results land in the table below; the theoretical column in `docs/COMPARISON.md` is
  updated only from these measured rows (LOC, tests, deploy artifact) plus the bench
  scenario outcomes.

## Results

| Date | Implementation (commit) | Scenario | Payload | Concurrency | Throughput | p95 | Idle RSS | Notes |
|---|---|---|---|---|---|---|---|---|
| 2026-12-26 | Go | 1 Ingest | 1024B | 16 | 1307.54 accepted/s, err 0 | 28.64ms | — | x86_64 Linux, Docker; 1000 events/run, 3 runs, median; NO warm-up run — protocol deviation. Image 24.1MB |
| 2026-12-26 | Cpp | 1 Ingest | 1024B | 16 | 331.55 accepted/s, err 0 | 48.34ms | — | x86_64 Linux, Docker; 1000 events/run, 3 runs, median; NO warm-up run — protocol deviation. Image 87.8MB |
| 2026-12-26 | Cpp | 3 DLQ path (+ replay) | — | — | pass | — | — | 7 attempts → DLQ → replay → delivered (`bench/dlq_scenario.py`, retry scale 0.0001, ~6.2s). Valid only under the recorded scale factor |
| 2026-12-26 | Cpp | 6 Footprint / ARM64 | — | — | not run | — | — | not run — Jetson board unreachable from bench host 2026-12-26 |

Scenario 1 protocol deviation: the runs above had no warm-up run, contrary to
the reporting rule below (at least 3 runs after one warm-up run, median
reported). The median of 3 runs is reported; treat the numbers as comparable
between Go and Cpp under the same deviation, not as protocol-conformant
absolute values. Contract results are recorded separately: 11/11 checks for
Cpp via `docs/demo/contract/contract_test.py` (the same harness totals 66
across the other six implementations).
