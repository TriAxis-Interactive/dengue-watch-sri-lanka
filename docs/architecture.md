# Architecture & Engineering Standards

## 1. Modular Monolith Layering (`backend/app/`)

Every domain module follows strict unidirectional dependencies:

```text
api/v1/<domain>.py        -> HTTP routing, auth/RBAC dependencies, status codes
schemas/<domain>.py       -> Pydantic v2 input validation & explicit output DTOs
services/<domain>.py      -> Business rules, state machines, authorization invariants
repositories/<domain>.py  -> SQLAlchemy 2 + GeoAlchemy2 queries with enforced scope filters
models/<domain>.py        -> ORM & PostGIS table definitions
```

### Non-Negotiable Rules
1. **Never serialize ORM models directly** from API endpoints — always map through explicit response DTOs (`PublicRiskBandDTO`, `PhiReportDetailDTO`, etc.) to prevent accidental PII exposure.
2. **Row-level scoping in repositories**: PHI queries always filter by `actor.assigned_gn_codes`; MOH Admin queries always filter by `actor.assigned_moh_code`.
3. **Structured RFC 7807 errors**: Never leak stack traces, SQL errors, or internal file paths in HTTP responses.
4. **PII-safe structured logging**: Never log raw phone numbers, OTP codes, JWT tokens, or presigned URLs.

## 2. Sri Lanka Domain Invariants

- **Trilingual Support (`si`, `ta`, `en`)**: All user-facing strings, notifications, and PDFs support Sinhala, Tamil, and English with +30% UI text-expansion budget and Android 8+ fonts (`Noto Sans Sinhala`, `Noto Sans Tamil`, `Iskoola Pota`).
- **Complex-Script PDF Rendering**: Printable posters, PA announcement scripts, and PHI legal notices render via a HarfBuzz/Pango-backed engine inside Docker so Sinhala and Tamil ligatures shape accurately.
- **Epidemiology `NULL` vs `0`**: Missing historical months (e.g., 2010–2012) are stored as SQL `NULL` and displayed as `"No data"`, never coerced to `0`.
- **Colombo & CMC Rollup**: Colombo Municipal Council (`CMC`) is modeled as an MOH-level entity under `Colombo District (LK-11)` for canonical 25-district national totals while remaining visible in Colombo's MOH breakdown.
- **Local-Only Fever Diary**: Track B home-care fever logs live exclusively in client IndexedDB — never transmitted to backend servers.

## 3. Deferred Module Extension Hooks

- **Phase 9 (AI Breeding-Site Finder)**: `ContentScreeningProvider` protocol in `services/verification/` and feature flag `FEATURE_AI_BREEDING_FINDER` allow dropping in Gemini Vision without rewriting reporting or risk maps.
- **Phase 10 (1–2 Year Forecasting)**: Clean `dengue_cases` + `climate_obs` time-series tables and feature flag `FEATURE_FORECASTING` allow activating ML pipelines and the Atlas Forecast tab cleanly.
