# Deployment and operational checklist

## Boundaries

CreativeGraph handles fictional or customer-supplied graph metadata. It does not determine legal rights independently, infer true conversion uplift, certify brand compliance, or execute production creative changes. `verified` is an asserted metadata status. The Firefly adapter is explicit and isolated. Rights findings use the declared scenario date; approval is limited to current-day analyses and matching latest snapshot. The service uses server-local date, so choose UTC at deployment and agree business timezone semantics before rollout.

## Security model

- Every graph, run, audit and media lookup is tenant scoped. Static bearer tokens map to fixed tenant, principal and role at startup; use unique secret tokens. Reviewers cannot approve their own proposals even if assigned another token.
- Graph updates use optimistic concurrency. Approval and manual outbox insertion are atomic; duplicate approvals fail. Run submission has persisted idempotency, though concurrent duplicate analysis may perform computation twice before saving. Do not automatically dispatch a queued action; recheck current graph and license state at execution time.
- Immutable snapshot digests and result digests detect accidental modification, not an attacker with database write access. Audit records are append-only at the API layer, not signed or tamper-proof. The external advisory is untrusted and cannot bypass policy.
- The API caps mutation body size at 6 MiB and raster upload size at 5 MiB, validates MIME using actual decode, rejects animated/unsupported files and caps image pixels. Browser UI uses textContent, same-origin requests and CSP, and does not persist bearer tokens in localStorage. The input raster bytes retain original metadata; strip sensitive EXIF and scan uploads before enterprise use.
- No user-supplied URLs are fetched by the API. External adapters use fixed HTTPS endpoints; external advisory is opt-in and may transfer sensitive text. Do not expose operator MCP to untrusted callers.

## Required enterprise hardening

1. Replace static tokens with OIDC/OAuth2, enforce token expiry, revocation, fine-grained object-level grants and separation of duties; add per-tenant rate limits and quotas. Restrict administrative graph changes and demo seeding.
2. Use TLS at a reverse proxy with request/connection deadlines and request throttling. Restrict external network egress and store secrets in a secret manager; rotate credentials. Disable or protect interactive API documentation if required.
3. SQLite/WAL targets a single deployment host. Do not mount the database on a shared network filesystem or horizontally scale multiple containers against it. Migrate to PostgreSQL transactions and object storage for media; add tenant policies and backups. Use a graph database projection (Neo4j) or dedicated graph index at scale, plus embedding retrieval with explicit ACL filters. Implement retention, deletion, encrypted media and encrypted backups.
4. Add graph ingestion pipelines for AEM Assets, AEP and GenStudio only after obtaining access to the actual APIs; map asset identifiers, provenance, rights and tenant boundaries. Build Content Credentials/C2PA signature verification and versioned source-of-truth license reconciliation.
5. Validate brand metadata using approved human review and multimodal models. Replace lexical retrieval with evaluated embeddings and multimodal evidence; test recall/precision, retrieval ACL isolation and prompt injection resistance. Rights clearance must still traverse all lineage and fail closed on absent records.
6. For empirical forecasts, ingest privacy-compliant event data, build calibrated response models, conduct randomized experiments or justified causal estimation, report uncertainty and monitor drift. Do not claim current sensitivity ranges are causal estimates.
7. Add durable orchestration/checkpointing for long-running jobs, external action idempotency, manual outbox lease and execution receipts, retry/dead-letter policies, circuit breakers and reconciliation. No automatic execution worker ships in this release.
8. Add OpenTelemetry, structured security/event logging without secrets, alerting, SLOs, load tests, dependency lockfiles and vulnerability scanning, penetration testing, disaster recovery drills, and integration/e2e tests with actual provider entitlements. Set graph retention and storage quotas.

## Backup and recovery

Use the SQLite online backup API (`sqlite3.Connection.backup`) rather than copying a live WAL database file. Protect backups, test restoration on an isolated environment, and reconcile pending approvals/outbox before resuming. For a stopped service the database and associated WAL/SHM must be handled consistently. Restore only from trusted storage. See the deployment security model above.
