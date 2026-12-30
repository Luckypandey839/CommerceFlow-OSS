# Security policy

Use a private vulnerability reporting channel on the actual GitHub repository once it is created. Do not publish live tokens or exploit details in a public issue. The maintainer should enable private vulnerability reporting at publication.

## Threat model and known limitations

- High-entropy codes reduce guessing risk, but any printed code can be copied.
- A code hash is stored rather than its plaintext. The issuance response, CSV and QR contain full codes and must be kept secure.
- Revocation is irreversible through the API. Repeat checks are not proof of counterfeiting.
- Admin access uses one shared key. There is no per-user access control, MFA or login throttling.
- Public verification is not rate-limited in the application; deploy edge controls before public use.
- Verification event rows accumulate until an operator archives or deletes them using an appropriate maintenance process.
- No independent security audit has been completed.
- HTTPS, monitoring, backup and incident response remain operator responsibilities.

See [deployment guidance](docs/DEPLOYMENT.md).
