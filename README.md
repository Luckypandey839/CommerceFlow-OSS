# CommerceFlow OSS

**An open-source commerce operations toolkit started by Bionik Nutrition.**

CommerceFlow is designed for independent manufacturers and marketplace sellers who need practical tooling without a large engineering team. The first release focuses on unique product codes and verification, with a modular foundation for future inventory, catalogue and marketplace automation.

**Version:** 0.1.0 · **License:** MIT · **Status:** functional local MVP, not a production service.

## What works today

- Customer-facing, responsive product-code verification page.
- Merchant console secured by an environment-configured admin token.
- Generate 1–500 cryptographically random 128-bit product codes per batch.
- Download a CSV containing the new codes and their internal batch ID.
- First-check, repeat-check and unknown-code responses.
- Persistent SQLite storage; only SHA-256 digests of codes are stored.
- Batch summaries, counts of issued and uniquely checked codes, and total successful checks.
- Versioned HTTP JSON API, automated tests and CI configuration.
- Marketplace adapter interfaces for future integrations.

**Not implemented:** Amazon, Flipkart or Shopify integrations, live inventory sync, listing automation, ads analytics, orders, user accounts, RBAC, QR printing, code revocation and cloud deployment. No real marketplace accounts or customer data are required or included.

## Quick start

Requires Python 3.11+; no third-party Python or frontend dependencies.

From the repository root, on macOS or Linux:

```sh
export COMMERCEFLOW_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
printf 'Admin token for this session: %s\n' "$COMMERCEFLOW_ADMIN_TOKEN"
PYTHONPATH=backend python3 -m commerceflow.server
```

On Windows PowerShell:

```powershell
$env:COMMERCEFLOW_ADMIN_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(32))"
Write-Host $env:COMMERCEFLOW_ADMIN_TOKEN
$env:PYTHONPATH = "backend"
python -m commerceflow.server
```

1. Open http://127.0.0.1:8000.
2. Choose **Merchant console** and enter the token from your terminal.
3. Enter a sample product name and a public-safe batch reference, then generate codes.
4. Download the CSV immediately. The plaintext codes cannot be restored from the database.
5. Select **Verify product**, paste a generated code and verify it twice.
6. Refresh the merchant console to see the updated counts.

The local database is created automatically at `data/commerceflow.sqlite3`. Back it up and keep generated CSVs private. No real products are preloaded. Stop the server with Ctrl+C.

**Interpretation:** a code match means it was issued by this installation. It does not prove the physical product is genuine. A repeat check may be legitimate or may indicate copying. Lost codes or a lost issue response cannot be recovered from the database.

## Run with Docker (optional)

```sh
export COMMERCEFLOW_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
docker compose up --build
```

Open http://127.0.0.1:8000 and use the same token. The compose configuration binds to localhost and persists the SQLite file in a Docker volume. Docker is optional and its build requires access to the Python base image.

## Tests

```sh
PYTHONPATH=backend python3 -m unittest discover -s tests -v
```

On PowerShell, set `$env:PYTHONPATH = "backend"` before running the equivalent Python command. The GitHub Actions workflow runs the suite on Python 3.11 and 3.12.

### Optional browser smoke test

Install the optional Playwright test dependency and browser (not needed to run CommerceFlow):

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
PYTHONPATH=backend python3 tests/browser_smoke.py
```

If using a separately installed Chromium binary, set `CHROMIUM_PATH` to its executable path.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| COMMERCEFLOW_ADMIN_TOKEN | No default; required | Random ASCII token, >=32 characters, no spaces |
| COMMERCEFLOW_HOST | 127.0.0.1 | Bind address |
| COMMERCEFLOW_PORT | 8000 | HTTP port |
| COMMERCEFLOW_DB | data/commerceflow.sqlite3 | Database location |

The server does not automatically load `.env` files. Set variables in your shell or use Docker Compose.

## API

| Method | Endpoint | Authorization |
|---|---|---|
| GET | /api/v1/health | Public |
| POST | /api/v1/verify | Public |
| POST | /api/v1/admin/batches | Bearer token |
| GET | /api/v1/admin/summary | Bearer token |

See [API examples](docs/API.md), [architecture](docs/ARCHITECTURE.md), [roadmap](ROADMAP.md), [security](SECURITY.md) and [contribution guidelines](CONTRIBUTING.md).

## Publish to GitHub

Create an empty public repository named `commerceflow` in your own GitHub account (do not pre-initialize it with a README), extract this archive, then run from the project directory:

```sh
git init -b main
git add .
git commit -m "Initial CommerceFlow OSS verification MVP"
git remote add origin https://github.com/YOUR-ACCOUNT/commerceflow.git
git push -u origin main
```

Replace YOUR-ACCOUNT with your actual username or organization. If Git requests authentication, follow its secure browser or credential-manager flow. Never commit secrets, generated code CSVs, private inventory or database files.

Suggested repository topics: `ecommerce`, `product-verification`, `python`, `sqlite`, `open-source`, `automation`.

## Project reach

CommerceFlow is an early-stage project. No download figures, GitHub stars, external users, production installations or customer adoption are claimed. The gap it aims to fill is affordable, extensible commerce tooling for small businesses.

## License

MIT. See [LICENSE](LICENSE).
