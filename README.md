# saarthi-urban-mobility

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
