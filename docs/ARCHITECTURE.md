# Architecture

## Current system

```mermaid
flowchart TD
    UI[Browser UI] --> API[FastAPI /api/v1]
    API --> Auth[Admin-key guard]
    API --> Store[Verification store]
    Auth --> Store
    Auth --> QR[ReportLab SVG renderer]
    Store --> DB[(SQLite WAL)]
```

| Component | Responsibility |
|---|---|
| commerceflow/main.py | Request validation, API routes, authorization and static UI delivery |
| commerceflow/db.py | Database schema, persistence and transactional domain operations |
| commerceflow/qr.py | QR label rendering |
| commerceflow/static/ | Dependency-free browser interface |
| tests/ | Temporary database and API test suite |

The product table owns many issued codes. A code owns many verification events. Codes are generated using 128 bits of cryptographic randomness, stored using SHA-256 digests and displayed in the registry by six-character suffix only. SQLite foreign keys preserve references. A write transaction serializes verification read/update/event-write operations. Timestamps are UTC. There is no customer identifier, IP address or device fingerprint persisted in the database.

## Extension design

New commerce capability should live in its own domain module with explicit service interfaces and tests. Keep external HTTP calls outside verification transactions. Preserve the versioned API; when schema evolution begins, introduce explicit migrations before changing existing tables.

Proposed extension points (design intent only):
- Marketplace adapters: map provider-specific product, inventory and order data into domain records.
- Job execution: persistent queue, retries, idempotency and structured execution history.
- Events: durable outbox for integrations and notifications.
- Reporting: aggregate SKU-level and order-level operational metrics.

No marketplace adapter, queue, outbox, scheduled job, inventory sync or payment integration is implemented in this release.
