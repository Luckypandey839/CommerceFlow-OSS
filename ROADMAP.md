# Roadmap

This is a proposed roadmap, not a promise of release dates.

## v0.1 — Implemented
- [x] Customer product-code verification
- [x] Merchant batch generation and CSV export
- [x] Hash-only code persistence and repeat-check tracking
- [x] Summary dashboard and JSON API
- [x] SQLite database and automated tests
- [x] Marketplace adapter contract and repository documentation

## v0.2 — Verification hardening (planned)
- [ ] Code activation, revocation and lifecycle history
- [ ] Role-based accounts, token rotation and audit logging
- [ ] QR code and label print exports
- [ ] Idempotent batch creation and secure export recovery design
- [ ] Rate limiting, abuse monitoring and production deployment guidance

## v0.3 — Commerce operations (planned)
- [ ] Authorized marketplace connector pilots: Shopify, Amazon and Flipkart
- [ ] SKU mapping and inventory imports
- [ ] Catalogue validation and bulk export
- [ ] Orders and returns analytics
- [ ] PostgreSQL and versioned database migrations

## v0.4 — Analytics and automation (planned)
- [ ] Read-only advertising reports: spend, sales, ACOS and ROAS
- [ ] Rules and approval workflows for suggested changes
- [ ] Background sync jobs, retries and operational monitoring

No platform API access or live integration is assumed. Any future write action should require explicit authorization.
