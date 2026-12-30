# Architecture

```text
Browser (customer + merchant console)
            |
            | same-origin HTTP / JSON
            v
backend/commerceflow/server.py
            |
            v
modules/verification.py  --->  SQLite (batches + code digests)
modules/marketplace.py   --->  future external adapters (contract only)
```

The frontend is static HTML, CSS and JavaScript. Python's standard library handles HTTP routing; all SQL uses parameters. SQLite transactions commit each batch atomically and serialize the read/update sequence during a verification. No personal customer information is collected by the application.

## Extending the project

1. Create a domain module under `backend/commerceflow/modules`.
2. Define inputs, domain models and service methods separately from HTTP handlers.
3. For marketplace work, implement the `MarketplaceAdapter` protocol using approved platform APIs. The protocol provides normalized inventory and order models only; no network calls or connectors are shipped.
4. Add migrations, persistence and explicit authorization before exposing additional routes under `/api/v1`.
5. Add isolated unit tests and HTTP integration tests. Use synthetic fixtures instead of merchant data.
6. Add a UI view only after the backend flow works.

## Database design

- `batches`: ID, public product display name, public batch reference, creation timestamp.
- `codes`: SHA-256 digest (primary key), batch ID, check count, first and last check timestamps.

This release initializes its schema using CREATE TABLE IF NOT EXISTS. Introduce versioned migrations before evolving the schema on existing installations.

## Scope

Single-instance, local MVP. SQLite is appropriate for evaluation and modest local workflows; multiple replicas, production concurrency, robust observability, scheduled synchronization and PostgreSQL are future work.
