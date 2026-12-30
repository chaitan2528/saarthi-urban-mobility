# 01 — Project Overview

> **Document Status:** Baseline Blueprint (Documentation Phase)  
> **Project:** SAARTHI (`saarthi-urban-mobility`)  
> **Full Form:** Smart AI-Assisted Route, Transit & Human-centric Intelligence  
> **Target City:** Chhatrapati Sambhajinagar, Maharashtra, India  
> **Hackathon Theme:** Inclusive & Intelligent Urban Mobility  
> **Challenge:** Building Smarter Public Transportation Journey Planning Solutions  

---

## 1. Purpose & Executive Summary

**SAARTHI** is a production-minded hackathon prototype for an inclusive, multimodal public transportation journey-planning platform focused on **Chhatrapati Sambhajinagar, Maharashtra, India**.

Public transport commuters often need to piece together fragmented information—stops, routes, transfers, fares, timings, service disruptions, and physical accessibility—across word of mouth, informal notes, and disconnected sources. SAARTHI brings these elements into a single web platform that helps commuters **discover, understand, and compare** suitable journeys using deterministic backend routing paired with strictly guarded AI assistance.

### Core Principle

> The primary objective is **not** to maximize the number of AI features or technologies showcased. The primary objective is to help real commuters make **reliable, affordable, and accessible** transportation decisions based on trustworthy data.

---

## 2. Decision Legend

All SAARTHI documentation uses the following status labels so confirmed requirements are never confused with recommendations or unresolved questions:

| Label | Meaning |
|---|---|
| **`CONFIRMED`** | Explicitly established by the project charter / master instruction. |
| **`PROPOSED`** | Recommended engineering default awaiting team confirmation. |
| **`OPEN DECISION`** | Requires stakeholder or team input before implementation begins. |

---

## 3. Problem Statement

Commuters in mid-sized and growing Indian cities such as Chhatrapati Sambhajinagar face seven interconnected barriers when planning journeys:

1. **Discovery gap:** Difficulty identifying all available transportation options between an origin and destination.
2. **Route opacity:** Unclear public transport routes, stop names, and landmark references.
3. **Transfer friction:** Poor visibility into how different modes (e.g., bus, auto-rickshaw, rail station access, walking) connect.
4. **Cost uncertainty:** Lack of transparent, comparable journey cost estimates before travelling.
5. **Time uncertainty:** Difficulty comparing estimated travel durations, waiting assumptions, and walking time.
6. **Availability & freshness gaps:** Unclear whether a service is scheduled, estimated, community-reported, disrupted, or unknown.
7. **Accessibility exclusion:** Most journey planners treat accessibility as an afterthought, failing wheelchair users, elderly commuters, people with reduced mobility, low-vision users, and first-time or non-English-speaking riders.

---

## 4. Target Context: Chhatrapati Sambhajinagar

- **Geographic Scope (`CONFIRMED`):** Chhatrapati Sambhajinagar urban area and immediate commuter corridors, Maharashtra, India.
- **Map Coordinate System (`PROPOSED`):** WGS 84 (`EPSG:4326`) for storage and API exchange; displayed via Leaflet and OpenStreetMap tiles.
- **Time Zone (`PROPOSED`):** Store all timestamps in UTC (`TIMESTAMPTZ` / ISO 8601 `Z`); present local times to commuters in IST (`Asia/Kolkata`, UTC+05:30).
- **Currency (`CONFIRMED` / `PROPOSED`):** Indian Rupee (`INR`), stored internally as integer **paise** to avoid floating-point rounding errors.
- **Transit Ecosystem Categories (`PROPOSED` — operator details pending verification):** The platform models generic transport modes (`walk`, `city_bus`, `regional_bus`, `rail`, `auto_rickshaw`, `shared_auto`, `cycling`). Specific local operators, official route numbers, stop lists, fare charts, and schedules are **not** assumed in this document and must be onboarded under [03-data-strategy.md](03-data-strategy.md).
- **Languages (`OPEN DECISION`):** English is baseline for MVP; Marathi and Hindi support are strongly recommended for local inclusivity (see `OD-01`).

---

## 5. Primary Services & Delivery Scope

| # | Service | MVP Priority | Status | Notes |
|---|---|---|---|---|
| 1 | Smart Journey Planner | **P0 (Core)** | `CONFIRMED` | Origin/destination search, deterministic options, map + text itinerary |
| 2 | Multimodal Transportation Planning | **P0 (Core)** | `CONFIRMED` | Combines available verified/configured modes and walk legs |
| 3 | Journey Comparison & Fare Estimation | **P0 (Core)** | `CONFIRMED` | Side-by-side time, cost range, transfers, walk distance, data status |
| 4 | Inclusive & Accessibility-Aware Planning | **P0 (Core)** | `CONFIRMED` | Accessibility filters, penalties/constraints, WCAG-conscious UI |
| 5 | Gemini-Powered AI Mobility Assistant | **P1 (AI Layer)** | `CONFIRMED` | Natural-language intent extraction, multilingual phrasing, grounded explanations |
| 6 | Public Transport Explorer | **P2 (Secondary)** | `CONFIRMED` | Browse stops, routes, corridors, and provenance metadata |
| 7 | Transport Updates & Community Reporting | **P2 (Secondary)** | `CONFIRMED` | Commuter reports with provenance tags, moderation queue, Gemini triage |
| 8 | Administrative Dashboard & Mobility Analytics | **P2 (Secondary)** | `CONFIRMED` | Dataset provenance management, report moderation, aggregated usage metrics |

### Explicitly Out of Scope for Initial MVP (`PROPOSED`)

- Real-time GPS vehicle tracking or live ETA prediction (unless an official live feed is verified and provided).
- In-app ticket booking, digital payments, or wallet integration.
- Native iOS/Android apps (MVP is a mobile-first responsive web application).
- Automated scraping of third-party websites without explicit permission.
- Turn-by-turn voice navigation outdoors (accessible text steps are provided instead).

---

## 6. Approved Technology Direction

| Layer | Technology | Status | Rationale |
|---|---|---|---|
| Frontend | React, TypeScript, Tailwind CSS | `CONFIRMED` | Mature typed SPA stack suited for responsive, accessible UI |
| Backend | Python, FastAPI | `CONFIRMED` | Strong typing (Pydantic), OpenAPI docs, fast integration with routing & AI libraries |
| Database | PostgreSQL + PostGIS | `CONFIRMED` | Relational integrity plus geospatial indexing/queries |
| AI | Google Gemini API (backend-only) | `CONFIRMED` | Intent parsing, multilingual communication, grounded explanations, report classification |
| Maps | Leaflet + OpenStreetMap | `CONFIRMED` | Open, lightweight interactive mapping without proprietary lock-in |
| Routing | NetworkX and/or OSRM | `CONFIRMED` | NetworkX for multimodal graph routing (`PROPOSED` MVP default); OSRM optional for road/walk geometry |
| Architecture | Modular Monolith | `PROPOSED` | Lowest operational complexity for hackathon speed while preserving strict module boundaries |
| Version Control | Git + GitHub | `CONFIRMED` | Collaborative workflow; see [CONTRIBUTING.md](../CONTRIBUTING.md) |

---

## 7. Core Architectural Principles

1. **Modular monolithic MVP:** Clear separation between `frontend/`, `backend/app/api`, `services`, `routing`, `ai`, and `db` without premature microservices overhead.
2. **Deterministic core, AI edge:** Gemini **never** invents routes, fares, schedules, or availability. Backend services own authoritative calculations.
3. **Data honesty:** Every transport entity and journey leg exposes explicit reliability (`data_status`), source, and timestamp metadata.
4. **Accessibility by design:** Accessible journeys and WCAG 2.1 AA UI patterns are built into P0, not bolted on later.
5. **Security by default:** Backend-only API keys, strict validation, RBAC, rate limiting, safe uploads, and minimal logging. See [08-security-and-privacy.md](08-security-and-privacy.md).

---

## 8. Success Criteria (Hackathon Prototype)

| Dimension | Measurable Target (`PROPOSED`) |
|---|---|
| Journey Planning | Return ranked multimodal options (or clear "unavailable" state) with transparent provenance tags |
| Accessibility | Filtering by wheelchair/step-free/reduced-walking alters route scoring and explains missing accessibility data |
| AI Guardrails | 100% of structured Gemini outputs pass Pydantic validation; simulated Gemini outage degrades gracefully to standard form search |
| Data Integrity | Zero unlabelled fabricated schedules or fares presented as live/verified data |
| Usability & A11y | Mobile viewport usable down to `360px` width; complete keyboard navigation for core planner flow |
| Security | Zero secrets committed to Git; unauthenticated access blocked on admin/moderator routes |

---

## 9. Development Workflow Roadmap

| Phase | Deliverable | Current Status |
|---|---|---|
| Phase 1 | Project documentation | **In Progress** |
| Phase 2 | Requirements analysis | **In Progress** (`02-requirements.md`, `03-data-strategy.md`) |
| Phase 3 | UI/UX planning & wireframes | **Blueprint Created** (`04-ui-ux-wireframes.md`) |
| Phase 4 | System architecture | **Blueprint Created** (`05-architecture.md`, `07-api-spec.md`, `08-security-and-privacy.md`) |
| Phase 5 | Database design | **Blueprint Created** (`06-database-schema.md`) |
| Phase 6 | Backend implementation | Not Started |
| Phase 7 | Frontend implementation | Not Started |
| Phase 8 | Gemini integration | Not Started |
| Phase 9 | GIS & journey-planning implementation | Not Started |
| Phase 10 | Integration testing | Not Started (`09-testing-strategy.md`) |
| Phase 11 | Security testing | Not Started (`08-security-and-privacy.md`, `09-testing-strategy.md`) |
| Phase 12 | Deployment | Not Started |

---

## 10. Open Decisions

| ID | Topic | Options | Status |
|---|---|---|---|
| `OD-01` | MVP UI & AI languages | English only vs. English + Marathi vs. English + Marathi + Hindi | `OPEN DECISION` |
| `OD-02` | Official transit dataset source | Team-collected CSV/GeoJSON, municipal/open GTFS, or explicitly flagged demo fixtures | `OPEN DECISION` |
| `OD-03` | Hosting target for demo | Local Docker Compose, cloud PaaS, or hybrid | `OPEN DECISION` |
| `OD-04` | Local dev container strategy | Docker Compose required for PostGIS vs. optional native PostgreSQL | `OPEN DECISION` |
| `OD-05` | Team feature ownership | Assign leads for frontend, backend/routing, data/GIS, and AI/QA | `OPEN DECISION` |

---

## 11. Cross-References

- Requirements & acceptance criteria: [02-requirements.md](02-requirements.md)
- Data sources, reliability, and gaps: [03-data-strategy.md](03-data-strategy.md)
- UI/UX & wireframes: [04-ui-ux-wireframes.md](04-ui-ux-wireframes.md)
- System architecture: [05-architecture.md](05-architecture.md)
- Database schema: [06-database-schema.md](06-database-schema.md)
- API specification: [07-api-spec.md](07-api-spec.md)
- Security & privacy: [08-security-and-privacy.md](08-security-and-privacy.md)
- Testing strategy: [09-testing-strategy.md](09-testing-strategy.md)
- Contribution workflow: [CONTRIBUTING.md](../CONTRIBUTING.md)
