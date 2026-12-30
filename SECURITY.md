# Security and deployment

CommerceFlow 0.1 is a local evaluation MVP. It is **not audited or ready for public production deployment**.

## Existing safeguards
- Random 128-bit verification codes; only digests persisted.
- Admin bearer token is required, has no bundled default and is compared in constant time.
- Parameterized SQL, bounded JSON request bodies and batch sizes.
- No token in browser persistent storage; no application request logging.
- Same-origin static UI, security headers, no-store responses.

## Before exposing to the internet
- Replace the development HTTP server with a production deployment architecture; enforce HTTPS.
- Add rate limits, request concurrency limits, abuse protection and monitoring at a trusted gateway.
- Use a proper identity provider, role-based access, audit records and token rotation.
- Protect database volumes and CSV files with access controls, retention policies and backups.
- Treat listed product and batch metadata as public; never place customer or confidential details in them.
- Add code activation/revocation, replay/idempotency controls and a recovery design for interrupted batch exports.
- Add privacy/legal review, security testing and a vulnerability-response process.

Anyone with a product code can check it repeatedly. A database match is not definitive proof of authenticity; copied codes can still match. Counts are aggregate successful requests, not unique customers.

After publishing the repository, report security issues using GitHub's private vulnerability reporting if enabled, or privately contact the repository maintainer. Avoid posting exploitable details or secrets publicly.
