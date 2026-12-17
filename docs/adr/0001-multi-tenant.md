# ADR 0001 — Multi-tenancy

**Status:** Accepted (implementation deferred to v2)  
**Date:** 2026-12

## Context

The MVP uses a single shared `API_KEY` for auth. All endpoints and events belong to one implicit tenant. This is sufficient for a self-hosted single-operator deployment.

Requests for multi-tenancy: isolate events/endpoints per customer API key; query filters must enforce `tenant_id` boundaries; migrating six implementations in parallel is non-trivial.

## Decision

Defer multi-tenancy to v2. The database schema uses a nullable `tenant_id` migration path so the change will be additive. The single `API_KEY` auth layer is replaced in v2 by an API-key → tenant binding table.

## Consequences

- v1 deployments are single-tenant by design; document clearly.
- v2 migration is additive — no existing rows need transformation, only new columns/tables.
- No production code changes in v1 — only the ADR and ROADMAP entry.

## Migration sketch (v2)

### New table: `api_keys`

```sql
CREATE TABLE api_keys (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id   UUID NOT NULL,
    key_hash    TEXT NOT NULL UNIQUE,   -- SHA-256(raw_key), never store raw
    name        TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at  TIMESTAMPTZ
);
```

### Additive columns on existing tables

```sql
-- Step 1: add nullable (zero downtime, old rows get NULL = "default tenant")
ALTER TABLE endpoints  ADD COLUMN tenant_id UUID REFERENCES api_keys(tenant_id);
ALTER TABLE events     ADD COLUMN tenant_id UUID REFERENCES api_keys(tenant_id);
ALTER TABLE deliveries ADD COLUMN tenant_id UUID REFERENCES api_keys(tenant_id);
ALTER TABLE dlq        ADD COLUMN tenant_id UUID REFERENCES api_keys(tenant_id);

-- Step 2: backfill with a sentinel default tenant UUID (optional for existing data)
-- UPDATE endpoints SET tenant_id = '<default-tenant-uuid>' WHERE tenant_id IS NULL;

-- Step 3: add NOT NULL after backfill
-- ALTER TABLE endpoints ALTER COLUMN tenant_id SET NOT NULL;

-- Step 4: index for all claim and list queries
CREATE INDEX ON endpoints  (tenant_id);
CREATE INDEX ON events     (tenant_id);
CREATE INDEX ON deliveries (tenant_id);
```

### Query changes required (all 6 implementations)

Every claim, list, and get query gains `WHERE tenant_id = $1`:

```sql
-- Before
SELECT * FROM endpoints WHERE active = true;

-- After
SELECT * FROM endpoints WHERE tenant_id = $1 AND active = true;
```

Affected query sites per implementation: ~8–12 (endpoints CRUD, events CRUD, delivery claim, DLQ).

### Effort estimate

| Implementation | Effort | Notes |
|---|---|---|
| Go | 1 day | type-safe, easy to grep all query sites |
| Rust | 1.5 days | sqlx compile-time checks catch missing binds |
| Python | 0.5 days | dynamic SQL, grep + test |
| Node.js | 0.5 days | same |
| Java | 2 days | JDBC hand-written SQL + integration test suite |
| PHP | 1 day | PDO, SQLite compat to maintain |

**Total: ~6.5 person-days** to migrate all six implementations to multi-tenant. Shared schema migration is one `.sql` file; per-language work is query rewrites and auth middleware.
