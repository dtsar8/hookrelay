# ADR 0001 — Multi-tenancy

**Status:** Accepted (implementation deferred to v2)  
**Date:** 2026-12

## Context

The MVP uses a single shared `API_KEY` for auth. All endpoints and events belong to one implicit tenant. This is sufficient for a self-hosted single-operator deployment.

Requests for multi-tenancy: isolate events/endpoints per customer API key; query filters must enforce `tenant_id` boundaries; migrating six implementations in parallel is non-trivial.

## Decision

Defer multi-tenancy to v2. The database schema reserves a nullable `tenant_id` column path (not yet added) so the migration will be additive. The single `API_KEY` auth layer is replaced in v2 by an API-key → tenant binding table.

## Consequences

- v1 deployments are single-tenant by design; document clearly.
- v2 migration requires: add `tenant_id` column to `endpoints`, `events`, `deliveries`, `dlq`; add `api_keys` table; add `WHERE tenant_id = $1` to all claim and list queries across six implementations.
- No production code changes in v1 — only the ADR and ROADMAP entry.
