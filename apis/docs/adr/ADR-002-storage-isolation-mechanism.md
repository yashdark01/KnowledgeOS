# ADR-002: Storage Isolation Mechanism

- **Status:** Proposed (pending live container spike verification)
- **Decision:** Enforce opaque namespaces (`{tenant_id}__{workspace_id}`, max 63 chars, validated in `domain/namespace.py`). Do not use raw workspace names/slugs as isolation boundaries.
- **Security Implication:** Cache keys include `kos:{namespace}:query:{hash}` to prevent cross-tenant cache hits.
- **Validation Evidence:** `apis/scripts/phase0/02_isolation_probe.py`, `apis/tests/phase0/test_namespace.py`, `apis/tests/phase0/test_isolation.py`.
