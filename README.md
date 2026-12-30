# CommerceFlow OSS

[![CI](https://github.com/Luckypandey839/CommerceFlow-OSS/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Luckypandey839/CommerceFlow-OSS/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**An open-source product verification and commerce automation foundation, initiated by Bionik Nutrition.**

CommerceFlow helps independent manufacturers and sellers register product SKUs, issue unique verification codes, generate printable QR labels and track checks. This is an early-stage, self-hosted MVP (v0.1.0), not an established marketplace integration or proven anti-counterfeit service.

## What's available

| Feature | Status |
|---|---|
| Responsive public verification page and admin workspace | Implemented |
| SKU registry, batch issuance (1–100 codes/request), 128-bit random codes | Implemented |
| Printable SVG QR labels and issued-code CSV export | Implemented |
| First, repeat, revoked and unknown code outcomes | Implemented |
| SQLite persistence, atomic check updates and verification event history | Implemented |
| Code revocation, paginated registry and aggregate metrics | Implemented |
| Admin-key protected REST API and interactive OpenAPI documentation | Implemented |
| Automated API, persistence, concurrency and QR rendering tests | Implemented |
| Dockerfile, Compose configuration and GitHub Actions workflow | Implemented; Docker build and container health check passed in [hosted CI](https://github.com/Luckypandey839/CommerceFlow-OSS/actions/runs/52726874229) |
| Amazon, Flipkart, Shopify, accounting, inventory and ad integrations | Planned, not implemented |
| User accounts, role-based access, rate limits, alerting and multi-tenancy | Planned, not implemented |
| Package registry release and adoption statistics | Not claimed |

A registered code does **not** establish the authenticity of a physical item: copied codes can still be checked. A repeat check should prompt investigation, not an automatic counterfeit conclusion.

## Start locally

Requirements: Python 3.11+ and a terminal. From the extracted project directory:

```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
export COMMERCEFLOW_ADMIN_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export COMMERCEFLOW_PUBLIC_URL=http://localhost:8000
python -m uvicorn commerceflow.main:app --host 127.0.0.1 --port 8000
```

Save the generated key securely (e.g. copy it from `printenv COMMERCEFLOW_ADMIN_KEY` to a password manager; never commit it). On PowerShell, set environment variables using `$env:COMMERCEFLOW_ADMIN_KEY = (python -c "import secrets; print(secrets.token_urlsafe(32))")` and `$env:COMMERCEFLOW_PUBLIC_URL = "http://localhost:8000"`.

Open http://localhost:8000. The admin feature is disabled if the key is absent or shorter than 24 characters. The local database is created automatically at `data/commerceflow.db`.

### Try the complete workflow

1. Open **Workspace** and authenticate using the environment's admin key.
2. Register an invented SKU such as `DEMO-001` and an invented product name.
3. Select the product, enter a batch and generate codes.
4. Export the CSV and download the SVG QR labels. Save these securely before locking or reloading the workspace; the full codes cannot be recovered from the database.
5. Open **Verify product** and paste a generated code. Submit twice to see first and repeat check outcomes.
6. Revoke the code in the admin registry, then verify again to see the revoked result.

For QR scanning on a phone, deploy to a trusted, phone-accessible HTTPS origin, configure `COMMERCEFLOW_PUBLIC_URL` **before issuing labels**, and regenerate labels if the origin changes. A QR containing localhost will not reach your workstation from a phone. QR labels open the page with the code prefilled; visitors explicitly submit to record a check.

## Docker

```bash
cp .env.example .env
# Edit .env with a freshly generated admin key (see command in .env.example).
docker compose up --build -d
docker compose logs -f
```

Compose binds the application to localhost:8000, runs as a non-root user and persists SQLite in a named volume. Stop with `docker compose down`; do not use `down -v` unless you intend to destroy data. Back up the database with SQLite's backup API or after stopping the service; do not copy an active WAL-mode database file alone.

Use an HTTPS reverse proxy for external access, add edge rate limits and monitoring, and follow [deployment guidance](docs/DEPLOYMENT.md) before any real public rollout.

## API

Base path: `/api/v1`. Browse interactive docs at http://localhost:8000/docs and the specification at /openapi.json. Admin operations require an `X-Admin-Key` header. Public verification does not require a key.

| Method | Endpoint | Access |
|---|---|---|
| GET | /health | Public |
| POST | /verify | Public |
| GET, POST | /products | Admin |
| GET, POST | /codes | Admin |
| POST | /qr | Admin |
| POST | /codes/{id}/revoke | Admin |
| GET | /stats | Admin |

See [API examples](docs/API.md) and [architecture](docs/ARCHITECTURE.md).

## Try the reproducible demo

After installing the test extra, run `python examples/demo.py`. It creates a temporary synthetic catalog, issues a code, renders its QR label, verifies it twice, revokes it and verifies once more. It prints the actual API outcomes and removes all temporary data on exit. No credentials or production records are needed.

For a full browser walkthrough, see [Browser verification and screenshots](docs/DEMO.md). The browser job runs in CI; screenshots are available as workflow artifacts after a successful run.

## Tests

```bash
python -m pip install -e ".[test]"
python -m unittest discover -s tests -v
node --check commerceflow/static/app.js
```

The unit/integration tests use temporary SQLite files and synthetic data only; no network credentials or external marketplace access is needed.

## Project status

- [Roadmap](ROADMAP.md)
- [Contribution guidelines](CONTRIBUTING.md)
- [Security policy and limitations](SECURITY.md)
- [MIT license](LICENSE)
- [Changelog](CHANGELOG.md)

[Pilot and feedback guide](docs/PILOT.md): try the system with fictional products and report reproducible issues or integration requirements.

No production adoption, download volume, external contributor count or criticality score is asserted. This project is an early-stage public source release and has not been published to a package registry.

## Fork or publish your own repository

Create an empty public repository on GitHub (without adding a README or license). Review the files and run the tests, then use:

```bash
git init -b main
git add .
git commit -m "Initial CommerceFlow OSS MVP"
git remote add origin https://github.com/YOUR-USERNAME/commerceflow-oss.git
git push -u origin main
git tag v0.1.0
git push origin v0.1.0
```

Replace YOUR-USERNAME with your actual account or organization. Review Actions results, consider branch protection, and optionally create a release from the tag. Do not commit keys, generated labels, database files or customer data.
