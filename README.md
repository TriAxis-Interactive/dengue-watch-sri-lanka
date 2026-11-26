# Dengue Watch Sri Lanka

A trilingual (**Sinhala**, **Tamil**, **English**) web and Progressive Web App (PWA) platform connecting Sri Lankan citizens, Public Health Inspectors (PHIs), Medical Officer of Health (MOH) offices, and the National Dengue Control Unit (NDCU) for dengue prevention, historical epidemiology exploration, verified citizen reporting, and timely public health alerts.

## Architecture Overview

- **Frontend (`frontend/`)**: Next.js 15 (App Router, strict TypeScript), Tailwind CSS, `next-intl` (`si`, `ta`, `en`), MapLibre GL JS, PWA offline support.
- **Backend (`backend/`)**: Python 3.12 FastAPI Modular Monolith, SQLAlchemy 2 (async) + GeoAlchemy2, Alembic migrations, Celery + Redis async workers, Pydantic v2 strict DTOs.
- **Database & Storage**: PostgreSQL 16 + PostGIS 3.4, Redis 7, private S3-compatible storage (MinIO locally).
- **Contract Sync**: OpenAPI 3.1 schema exported from FastAPI -> generated TypeScript client types in `frontend/src/lib/api/schema.d.ts`.

## Phased Delivery Plan

- **Phase 0**: Engineering Foundation, Clean Architecture & DevSecOps *(current)*
- **Phase 1**: Spatial Administrative Core (District/MOH/GN in PostGIS) & Trilingual PWA Shell
- **Phase 2**: Phone OTP Auth, Strict RBAC, Immutable Audit Trail & PDPA Core
- **Phase 3**: District Case Atlas (2010–Present) & Auditable Epidemiology Pipeline
- **Phase 4**: Trilingual Education Hub (Tracks A & B), Clinical CMS & Care Finder
- **Phase 5**: Citizen Reporting Capture, Media Privacy Worker & 7-Layer Verification
- **Phase 6**: PHI/MOH Operations Console, SLA Escalations & Privacy-Preserving GN Risk Map
- **Phase 7**: Multi-Channel Alerts, Rules Engine & Role-Based Approval Gate
- **Phase 8**: Security Hardening, Field QA, Pilot Telemetry & Launch Readiness
- **Phase 9 *(Deferred)***: AI Breeding-Site Finder (Gemini Vision plug-in)
- **Phase 10 *(Deferred)***: 1–2 Year Forecasting Engine (ARIMA/LightGBM/GAM plug-in)

## Local Quickstart

```bash
cp .env.example .env
docker compose up --build
```

- Backend OpenAPI Docs: `http://localhost:8000/docs`
- Backend Health Check: `http://localhost:8000/health/ready`
- Frontend App: `http://localhost:3000`
- MinIO Console: `http://localhost:9001`

## Security & Privacy Principles

- Built for Sri Lanka's **Personal Data Protection Act, No. 9 of 2022 (PDPA)**: minimal PII (phone via OTP, never NIC), explicit trilingual consent, self-service export/deletion.
- Automatic face and license-plate blurring before private S3 storage; short-lived presigned URLs only.
- No public maps of individual household reports; aggregate GN risk bands with minimum-data thresholds (`"Not enough data"`).
- Strict clinical content review gating and non-diagnosis disclaimers on all medical guidance.
