# Deployment checklist

This MVP is suitable for local evaluation and controlled pilots. For a real public verification service:

- Configure a long, randomly generated admin key. Share only with authorized operators and rotate it by changing the environment and restarting.
- Serve the application behind a TLS reverse proxy on a stable HTTPS origin. Configure that origin before issuing printed QR labels.
- Add rate limits on public verification and admin routes, request body limits, monitoring, availability checks and database backup/restore procedures.
- Protect exported CSVs and labels. Treat full codes as bearer-like product identifiers. Do not allow logs, third-party analytics or proxies to capture verification request bodies or admin headers.
- Prefer one application instance sharing one persistent local SQLite volume. Do not run multiple independent database replicas; use a managed relational database and migrations for future horizontal scaling.
- Restrict admin access at an ingress/network layer where possible. The shared-key scheme has no per-user authorization, audit identities, session management or MFA.
- Establish verification event retention and privacy policies. Events are not automatically pruned.
- Test QR codes with your actual printing process, packaging, lighting and target phones before a production run.
- Update dependencies, review vulnerability advisories and conduct a security review prior to production.
