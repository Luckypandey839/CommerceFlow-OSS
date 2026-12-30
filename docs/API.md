# REST API v1

All examples use synthetic data. Start the service using the README and set `COMMERCEFLOW_ADMIN_KEY` in the calling shell. For Compose, export the same key securely before making requests.

```bash
BASE=http://localhost:8000/api/v1
curl -sS "$BASE/health"
curl -sS -X POST "$BASE/products" \
  -H "X-Admin-Key: $COMMERCEFLOW_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"sku":"DEMO-001","name":"Demo Product"}'
# Substitute the returned product ID below.
curl -sS -X POST "$BASE/codes" \
  -H "X-Admin-Key: $COMMERCEFLOW_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"product_id":1,"batch":"DEMO-B01","quantity":2}'
# Replace with ONE freshly issued code (not a real code in this document).
CODE=REPLACE_WITH_ISSUED_CODE
curl -sS -X POST "$BASE/qr" \
  -H "X-Admin-Key: $COMMERCEFLOW_ADMIN_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"code\":\"$CODE\"}" -o label.svg
curl -sS -X POST "$BASE/verify" \
  -H "Content-Type: application/json" \
  -d "{\"code\":\"$CODE\"}"
curl -sS "$BASE/codes?limit=50&offset=0" -H "X-Admin-Key: $COMMERCEFLOW_ADMIN_KEY"
curl -sS "$BASE/stats" -H "X-Admin-Key: $COMMERCEFLOW_ADMIN_KEY"
# Substitute the returned code record ID below.
curl -sS -X POST "$BASE/codes/1/revoke" -H "X-Admin-Key: $COMMERCEFLOW_ADMIN_KEY"
```

The issuance response includes full codes, record IDs, batch values and verification URLs. Full codes are not returned by the registry API. The admin QR endpoint renders any syntactically valid code into a label; issuing a code is a separate operation, and rendering does not register a code.

Verification outcomes are HTTP 200 with `status` of:
- `first_scan`: registered, not revoked, first recorded check.
- `repeat_scan`: registered, not revoked, at least one previous check.
- `revoked`: administrator revoked the record; count is unchanged.
- `unknown`: no registered record.

Registered results include product name, SKU, batch and successful check count. All well-formed unknown checks are stateless. Malformed codes return 422. Missing or incorrect admin key returns 401, disabled admin 503, duplicate SKU 409, missing product/code record 404. The registry uses offset pagination, and statistics reflect current database state; there is no snapshot guarantee across separate requests.

The stats field `verified` counts distinct codes with at least one successful check (including those later revoked); `repeat_scans` counts successful checks after the first. Both are usage signals, not sales or counterfeit counts.
