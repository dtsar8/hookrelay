# ADR 0002 — gRPC streaming vs. SSE for delivery status

**Status:** Deferred — SSE satisfies the acceptance criteria  
**Date:** 2026-12

## Context

The tech spec lists "gRPC streaming API" as a v2 item. The question is whether SSE (`GET /events/:id/attempts`) is sufficient for the MVP acceptance criterion "real-time delivery status".

## Options evaluated

| Option | Pros | Cons |
|---|---|---|
| SSE (current) | Stdlib in every language; works through any HTTP proxy; zero extra tooling for client | Unidirectional; no backpressure; polling DB every 500 ms |
| gRPC streaming | Bidirectional; backpressure; typed contract via `.proto` | Requires protoc + generated stubs in 6 languages; not browser-native (needs grpc-web); major scope increase |

## Decision

SSE satisfies the acceptance criterion. gRPC is deferred to v2 as a spike (prototype `.proto` + effort estimate per language), not as committed production code.

## Consequences

- SSE stays. The 500 ms poll interval is acceptable at this scale.
- A v2 spike (ROADMAP day 10) produces a `.proto` file and a person-day estimate for Rust and Go — no merge to main without its own dedicated day.
- If `LISTEN/NOTIFY` replaces the SSE poll (ROADMAP day 8 spike), the gRPC decision is re-evaluated with real latency numbers.
