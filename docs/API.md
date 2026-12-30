# HTTP API v1

All responses are JSON (except static assets). Use a JSON request body for POST. Keep admin requests on a trusted server or local browser. The following shell examples assume the token has already been set and the server is running.

## Generate a batch

```sh
curl -s http://127.0.0.1:8000/api/v1/admin/batches \
  -H "Authorization: Bearer $COMMERCEFLOW_ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"product":"Sample product","reference":"DEMO-001","quantity":2}'
```

Returns 201 with `batch_id`, `product`, `reference` and an array of new plaintext `codes`. Store the returned codes securely on receipt. Retrying creates a new batch; creation is not idempotent.

## Verify a code

```sh
curl -s http://127.0.0.1:8000/api/v1/verify \
  -H 'Content-Type: application/json' \
  -d '{"code":"REPLACE_WITH_A_GENERATED_CODE"}'
```

A correctly formatted but unissued code returns HTTP 200 and status `not_found`. A matching code returns `first_check` or `repeat_check`, plus public product and batch reference and the total count of successful requests for that code. Each successful check increments the count; repeated requests by the same person are not deduplicated.

## Summary

```sh
curl -s http://127.0.0.1:8000/api/v1/admin/summary \
  -H "Authorization: Bearer $COMMERCEFLOW_ADMIN_TOKEN"
```

Returns `issued`, `checked` (unique codes with at least one check), `checks` (all matching requests) and the newest 100 batch summaries. No plaintext codes are returned.

## Errors

- 400: Invalid data or JSON.
- 401: Missing or incorrect admin token.
- 404: Unknown route.
- 413: Missing/invalid size or body above 8 KiB.
- 415: Unsupported content type.
- 503: Database unavailable.

Errors contain an `error` message. Health is a process liveness check, not a readiness or database check.
