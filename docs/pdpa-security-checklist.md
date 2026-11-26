# PDPA & Security Engineering Checklist (Sri Lanka Act No. 9 of 2022)

This checklist tracks mandatory privacy and security controls enforced across Phases 0–8.

## Phase 0 — Baseline Security Foundation
- [x] Fail-fast production secret validation (`JWT_SECRET_KEY`, `PII_ENCRYPTION_KEY`, `PHONE_BLIND_INDEX_PEPPER`).
- [x] Structured JSON logging with automatic PII scrubbing (Sri Lankan phone numbers, JWTs, OTPs, S3 presigned signatures).
- [x] RFC 7807 structured errors (`application/problem+json`) with zero stack-trace leakage.
- [x] OWASP HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `CSP`, `HSTS` in staging/prod).
- [x] Private-by-default S3/MinIO bucket provisioning (`mc anonymous set none`).
- [x] Non-root Docker runtime users (`appuser` backend, `nextjs` frontend) & JSON-only Celery serialization.
- [x] Automated CI dependency vulnerability scanning (`pip-audit`, `npm audit`).

## Phase 2 — Identity, RBAC & PDPA Controls
- [ ] Minimal PII collection: OTP-verified mobile number, preferred language, home GN (**no NIC collected**).
- [ ] Phone numbers stored encrypted (AES-256-GCM) with keyed HMAC-SHA256 blind index.
- [ ] OTP codes hashed with 5-minute TTL, max 3 attempts, and Redis rate limiting.
- [ ] Rotating HttpOnly/Secure/SameSite refresh tokens with reuse detection.
- [ ] Strict GN-scoped repository filtering for PHIs + negative IDOR test coverage on every route.
- [ ] Immutable append-only `audit_logs` on all personal data and report actions.
- [ ] Trilingual (`si`/`ta`/`en`) versioned consent modal + self-service Data Export & Account Deletion.

## Phase 5–6 — Media Redaction, Reporting & Non-Stigma Aggregation
- [ ] Magic-byte MIME verification + decompression-bomb limits on all uploads.
- [ ] Automated face and vehicle license-plate Gaussian blurring prior to S3 storage (unblurred bytes shredded immediately).
- [ ] Raw EXIF stripped from stored pixels after verified timestamp/device metadata extraction.
- [ ] Short-lived presigned URLs only (<= 15 minutes); never expose raw bucket paths.
- [ ] Automated 12-month media purge job (exempting records with `is_legal_hold = true`).
- [ ] Reporter identity never disclosed to premises owners or public endpoints.
- [ ] Public GN Risk Map returns aggregate bands only with minimum-count threshold (`"Not enough data"`).
