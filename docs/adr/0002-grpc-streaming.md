# ADR 0002 — gRPC streaming vs. SSE for delivery status

**Status:** Deferred — SSE satisfies the acceptance criteria  
**Date:** 2026-12  
**Spike:** `docs/spike/hookrelay.proto`

## Context

The tech spec lists "gRPC streaming API" as a v2 item. The question is whether SSE (`GET /events/:id/attempts`) is sufficient for the MVP acceptance criterion "real-time delivery status".

## Options evaluated

| Option | Pros | Cons |
|---|---|---|
| SSE (current) | Stdlib in every language; works through any HTTP proxy; zero extra tooling for client | Unidirectional; no backpressure; polling DB every 500 ms |
| gRPC streaming | Bidirectional; backpressure; typed contract via `.proto`; lower overhead per message | Requires protoc + generated stubs in 6 languages; not browser-native (needs grpc-web); major scope increase |

## Decision

SSE satisfies the acceptance criterion. gRPC is deferred to v2 as a spike (prototype `.proto` + effort estimate per language), not as committed production code.

## Proto surface (spike)

The service definition in `docs/spike/hookrelay.proto` covers the full REST surface plus:

- `WatchDelivery(WatchDeliveryRequest) returns (stream DeliveryStreamMessage)` — replaces SSE `GET /events/:id/attempts`
- Typed `AttemptEvent` / `DoneEvent` discriminated union — cleaner than SSE event names
- `option go_package` / `option java_package` set for the two most likely first adopters

The proto adds no new semantics — it maps 1:1 to the existing REST contract.

## Effort estimate

| Implementation | Library | Effort | Notes |
|---|---|---|---|
| **Go** | `google.golang.org/grpc` + `protoc-gen-go` | **1.5 days** | Native gRPC support; replace `net/http` handlers with generated stubs |
| **Rust** | `tonic` + `prost` | **2 days** | `tonic` is mature; replace `axum` router; async streaming well-supported |
| Python | `grpcio` + `grpcio-tools` | 1 day | Well-documented; replace `http.server` |
| Node.js | `@grpc/grpc-js` | 1 day | Drop-in; replace `node:http` server |
| Java | `io.grpc:grpc-netty` + `protobuf-java` | 2.5 days | Javalin replaced by Netty; more boilerplate |
| PHP | `grpc` PECL extension | 3 days | Extension install complexity; least common path |

**Total: ~11 person-days** for all six, or **~3.5 days for the Go + Rust flagship pair**.

## Consequences

- SSE stays. The 500 ms poll interval is acceptable at this scale.
- A v2 spike (this ADR) produces `hookrelay.proto` and a person-day estimate — no merge to main without its own dedicated day per implementation.
- If LISTEN/NOTIFY replaces the SSE poll (see `spike/sse_listen_notify.rs`), the latency argument for gRPC weakens further; the main remaining reason to adopt gRPC would be typed contracts and backpressure for high-throughput consumers.
