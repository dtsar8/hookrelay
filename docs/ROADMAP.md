# Roadmap: sequential day-by-day plan

> Status: **backlog, not a commitment schedule**. Nearest actionable steps: days 1–4 (cleanup, CI). Days 5–12: as needed, no hard deadlines.

Roadmap after the baseline delivery is locked (6 implementations, tests, Docker smoke,
public repositories). Principle: **one focus per day, each day ends with green tests and a commit**;
order chosen by dependencies — first close open tails, then automate verifiability, then visual
materials, and only at the end — project decisions for v2 (spikes, no production code ahead).

## Day-by-day plan

| Day | Focus | Tasks | Done when |
|---|---|---|---|
| 1 | Cleanup and showcase | Delete duplicate `[node] Store + API + SSE` in Kanban (Done = 24); pin 6 repos + meta on GitHub profile; verify all links from root README by clicking | Done = 24 without duplicates; all links clickable |
| 2 | CI: Rust | GitHub Actions: `cargo test` (unit + integration with Postgres service) + Docker image build with `/health` smoke (catches stub-class bugs) | Workflow green on push |
| 3 | CI: Go, Python, Node | Equivalent workflows in three repos: tests + Docker build/smoke; Postgres as a service for integration | All three workflows green |
| 4 | CI: Java, PHP | Java: `mvn test` (Testcontainers in runner) + Docker build. PHP: `php tests/run_tests.php` + Docker build of both images (app+worker) | All workflows green; Java/PHP smoke in CI, not just bench |
| 5 | Contract test | One scenario against each of the four core implementations (Rust/Go/Python/Node) on a shared external receiver: headers, signature, pending→delivered transitions, idempotency; transcript in `docs/demo/` | Transcript in repo; contract divergences listed explicitly |
| 6 | Demo visuals | Screenshots: meta-repo home, project board, `/metrics`, delivery in receiver; terminal session GIF (asciinema/svg-term or equivalent) from live smoke | Images in `docs/demo/img/`, GIF plays without external assets |
| 7 | Public polish | Final pass on README (EN/DE): insert demo assets, verify anchors and absolute links, unify counters/ports; draft public announcement (publication = owner's separate decision) | No broken links; announcement ready as text |
| 8 | Spike: SSE without polling | Rust prototype: `LISTEN/NOTIFY` instead of 500 ms polling; latency/CPU measurement vs current; ADR note in `rust/docs/` | Decision recorded with numbers; spike code not merged without its own day |
| 9 | Spike: multi-tenant | ADR: `tenant_id` (nullable migration), API key → tenant binding, isolation in claim/list queries; migration effort estimate for 6 implementations | ADR accepted/rejected with justification; code untouched |
| 10 | Spike: gRPC | `.proto` prototype over the same state transitions as SSE; effort estimate for Rust and Go | Prototype .proto + person-day estimates per language |
| 11 | Release v0.1.0 | Tag `v0.1.0` in all seven repositories; GitHub Release drafts (published by owner); release summary page in meta | Tags in place; release drafts ready |
| 12 | Buffer and final check | Fixes from days 5–11; re-run grep scan on public texts (local paths, personal traces); update CHECKPOINT note in meta history | Scan clean; state captured in a commit |

## Dependencies

- Days 2–4 (CI) are independent across repos — parallelisable with multiple contributors; solo order above (cheapest builds first).
- Day 6 (demo) depends on day 5 (contract) — live scenario only.
- Days 8–10 are research-only, they do not block the release; each ends with an ADR, not production code in main.
- Day 11 (tags) — only after green CI (days 2–4) and final polish (day 7).

## Explicitly out of scope

- No rewriting of commit history again.
- No new implementations (Java/PHP already accepted as-is with their own history; the C++ implementation is a scoped exception under ADR 0003 — bench/edge role only, Go remains the flagship).
- No multi-tenancy/gRPC promises with deadlines before the spikes (days 9–10) are done.
