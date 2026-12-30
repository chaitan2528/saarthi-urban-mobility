PROJECT: SAARTHI — Smart AI-Assisted Route, Transit & Human-centric Intelligence.

PHASE: 6.4 — Public Transport Data Management APIs.

OBJECTIVE:

Build read-only public APIs and protected administrative management APIs for the existing public transport database.

EXISTING INFRASTRUCTURE:

- FastAPI
- PostgreSQL 17
- SQLAlchemy
- Pydantic v2
- Seven transport database models.
- Migration 0004 applied.
- Phase 6.3 CSV ingestion and validation tooling.
- Existing admin-token protection.

TASK 1 — INSPECT EXISTING CODE

Inspect existing transport models, schemas, routers, ingestion service and tests.

Reuse existing architecture. Do not duplicate functionality.

TASK 2 — PUBLIC READ APIs

Implement:

GET /api/v1/transport/agencies

GET /api/v1/transport/routes

GET /api/v1/transport/routes/{route_id}

GET /api/v1/transport/routes/{route_id}/stops

GET /api/v1/transport/stops

GET /api/v1/transport/stops/{stop_id}

GET /api/v1/transport/stops/nearby

GET /api/v1/transport/routes/{route_id}/schedules

GET /api/v1/transport/routes/{route_id}/fares

TASK 3 — SEARCH AND FILTERING

Support suitable query parameters:

- Route number.
- Route name.
- Agency.
- Transport mode.
- Data verification status.
- Stop name.
- Geographic radius.
- Pagination.

Nearby-stop search must use actual stored coordinates.

Do not invent coordinates for records with missing location information.

TASK 4 — DATA QUALITY TRANSPARENCY

Public responses must communicate:

- Verification status.
- Source.
- Last verified date.
- Whether information is estimated.
- Whether information is outdated.
- Whether information is unavailable.

Never expose unavailable data as confirmed information.

TASK 5 — ADMIN MANAGEMENT

Create protected endpoints for authorized administrators to:

- Create transport agencies.
- Register transport data sources.
- Create and update routes.
- Create and update stops.
- Manage route-stop sequences.
- Manage schedules.
- Manage fare records.

Prevent unauthorized modification.

Do not silently overwrite existing transport information.

TASK 6 — PERFORMANCE

Implement:
- Database pagination.
- Efficient relationship loading.
- Appropriate query filtering.
- Avoid N+1 query problems.
- Appropriate response models.

TASK 7 — TESTING

Test:
- All public endpoints.
- Missing records.
- Invalid UUIDs.
- Search and filtering.
- Pagination.
- Nearby-stop calculations.
- Missing coordinates.
- Data provenance.
- Verification status.
- Unauthorized administrative access.
- Duplicate prevention.

Include PostgreSQL integration tests where practical.

TASK 8 — DOCUMENTATION

Create:

backend/docs/transport_data_api.md

Document endpoints, query parameters, response formats, permissions and data-quality behaviour.

TASK 9 — VALIDATION

Run the complete test suite.

Run compilation checks.

Confirm all previous functionality remains intact.

Do not modify frontend files.
Do not modify .env.
Do not invent transport data.
Do not insert fake seed records.
Do not commit or push to GitHub.

First provide an implementation plan, then implement and report results.# saarthi-urban-mobility

AI-powered Inclusive Urban Mobility & Multimodal Journey Planning Platform for Chhatrapati Sambhajinagar.

**SAARTHI** — *Smart AI-Assisted Route, Transit & Human-centric Intelligence*

> **Project Phase:** Documentation & Architecture Blueprint (No application source code yet.)

---

## Overview

SAARTHI helps commuters in **Chhatrapati Sambhajinagar, Maharashtra, India** discover, understand, and compare public transportation journeys across travel time, estimated fare (`INR`), connectivity, data reliability, and individual accessibility requirements.

### Core Principles
- **Deterministic routing core:** Backend services (PostgreSQL/PostGIS + NetworkX, optional OSRM) calculate authoritative routes, transfers, and fares.
- **Guarded AI layer:** Google Gemini parses natural-language intent, supports multilingual phrasing, explains computed options, and triages reports—it **never** invents routes, fares, schedules, or live availability.
- **Data honesty:** Every stop, route, fare, and update exposes explicit `data_status` provenance (`verified`, `scheduled`, `estimated`, `community_reported`, `unavailable`) and timestamps.
- **Inclusive by design:** Accessibility requirements and WCAG 2.1 AA patterns are part of the core P0 planner.
- **Security by default:** Backend-only API keys, strict validation, RBAC, safe uploads, and privacy-preserving analytics.

---

## Planned Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, TypeScript, Tailwind CSS, Leaflet + OpenStreetMap |
| Backend | Python, FastAPI |
| Database | PostgreSQL + PostGIS |
| Routing | NetworkX (default MVP) + optional OSRM |
| AI | Google Gemini API (backend-only) |
| Collaboration | Git, GitHub |

---

## Documentation Blueprint

| Document | Purpose |
|---|---|
| [01 — Project Overview](docs/01-project-overview.md) | Vision, problem statement, scope, priorities, roadmap, open decisions |
| [02 — Requirements Analysis](docs/02-requirements.md) | Personas, roles, domain enums, functional/non-functional/accessibility/AI requirements |
| [03 — Data Strategy & Reliability](docs/03-data-strategy.md) | Provenance taxonomy, Chhatrapati Sambhajinagar gap audit, fixture rules, ingestion QA |
| [04 — UI/UX & Wireframes](docs/04-ui-ux-wireframes.md) | Design direction, responsive wireframes, accessibility checklist, error/empty states |
| [05 — System Architecture](docs/05-architecture.md) | Modular monolith design, planned repo layout, routing & Gemini guardrail flows |
| [06 — Database Schema](docs/06-database-schema.md) | PostGIS ERD, enums, tables, constraints, privacy rules, indexing |
| [07 — REST API Specification](docs/07-api-spec.md) | `/api/v1` endpoint matrix, schemas, provenance object, standard error envelope |
| [08 — Security & Privacy](docs/08-security-and-privacy.md) | Threat model, auth/RBAC, upload controls, AI safety, headers & logging |
| [09 — Testing Strategy](docs/09-testing-strategy.md) | Unit, integration, AI guardrail, accessibility, and security verification plan |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Branching, commits, PR hygiene, and multi-developer module ownership |
| [SECURITY.md](SECURITY.md) | Responsible disclosure, secret management, and contributor security rules |
| [.env.example](.env.example) | Placeholder environment variable template (never commit real secrets) |

---

## Data Reliability Notice

No official real-time transit GPS feeds or local route datasets are included in this repository yet. SAARTHI strictly distinguishes `verified`, `scheduled`, `estimated`, `community_reported`, and `unavailable` data and will never present mock or illustrative prototype fixtures as real-time transport information. See [docs/03-data-strategy.md](docs/03-data-strategy.md) for details.

---

## Setup Status

Application scaffolding begins after Phase 1–5 review and confirmation of open decisions in [docs/01-project-overview.md](docs/01-project-overview.md). Note that `.gitignore` currently contains the Python template and should be expanded for Node/Vite, OS, and upload artifacts before frontend/backend scaffolding begins.
