# 04 — System Architecture

> **Document Status:** Baseline Blueprint (Phase 4 — System Architecture)  
> **Project:** SAARTHI (`saarthi-urban-mobility`) — Chhatrapati Sambhajinagar, Maharashtra, India  
> **Source of Truth:** [README.md](../README.md), [01-project-overview.md](01-project-overview.md), [02-requirements.md](02-requirements.md), [03-data-strategy.md](03-data-strategy.md)  
> **Decision Labels:** `CONFIRMED` (charter requirement) · `PROPOSED` (recommended default) · `OPEN DECISION` (requires confirmation)

---

## 1. Architecture Overview

SAARTHI is designed as a **modular monolithic web platform** (`PROPOSED`) for inclusive, multimodal public transportation journey planning in **Chhatrapati Sambhajinagar, Maharashtra, India**.

The system cleanly separates five concerns while avoiding premature microservices complexity:

1. **Presentation layer (`frontend/`):** Mobile-first React + TypeScript + Tailwind CSS SPA with interactive Leaflet/OpenStreetMap maps paired with accessible, text-first itineraries.
2. **Application & API layer (`backend/app/api/`, `services/`):** Python + FastAPI REST service owning input validation, authentication/RBAC, journey orchestration, fare estimation, community report workflows, and provenance enforcement.
3. **Deterministic routing engine (`backend/app/routing/`):** NetworkX in-memory multimodal graph router (`PROPOSED` MVP default) with an optional OSRM client for footpath/road geometry.
4. **Guarded AI layer (`backend/app/ai/`):** Backend-only Google Gemini API gateway for natural-language intent parsing, multilingual phrasing, grounded journey explanations, and advisory report triage.
5. **Geospatial data layer (`PostgreSQL + PostGIS`):** Single relational and spatial source of truth storing transit topology, fare rules, accessibility flags (tri-state), provenance metadata, updates, reports, and aggregate non-PII search logs.

> **Reality Constraint:** No live vehicle GPS feeds or verified local transit datasets are currently present in this repository. The architecture treats `data_status` (`verified`, `scheduled`, `estimated`, `community_reported`, `unavailable`) as a mandatory contract on every transport record and response, and degrades honestly when data or external services are absent.

---

## 2. Architectural Principles

| Principle | Status | Architectural Enforcement |
|---|---|---|
| **Modular Monolith for MVP** | `PROPOSED` | Single deployable FastAPI backend and single React SPA with strict internal module boundaries (`api`, `services`, `routing`, `ai`, `db`, `core`). |
| **Deterministic Core, AI Edge** | `CONFIRMED` | Gemini **never** invents routes, fares, schedules, or availability. Backend services compute and validate all journey results. |
| **Strict Layer Separation** | `CONFIRMED` | Routers contain no SQL or routing algorithms; `ai/` performs no DB writes; `frontend/` contains no hardcoded transit data or backend secrets. |
| **Provenance & Data Honesty** | `CONFIRMED` | Every entity and journey leg exposes `data_status`, `source_name`, and `last_updated_at`. Worst-case rollup governs journey summaries (`unavailable > community_reported > estimated > scheduled > verified`). |
| **Inclusive & Accessible by Design** | `CONFIRMED` | Tri-state accessibility (`true` / `false` / `NULL`→`unavailable`) is enforced inside graph filtering, API payloads, and WCAG 2.1 AA UI patterns. |
| **Security by Default** | `CONFIRMED` | Backend-only API keys, parameterized ORM queries, Pydantic validation (`extra="forbid"`), server-side RBAC, rate limiting, safe uploads, and minimal logging. |
| **Graceful Degradation** | `CONFIRMED` | Unavailability of Gemini, OSRM, or map tiles must never prevent deterministic journey planning or text-itinerary reading. |
| **Environment-Driven Config** | `CONFIRMED` | All environment-specific settings and secrets load from validated environment variables (`.env.example` documents keys only). |

---

## 3. Proposed Technology Architecture

| Concern | Technology | Status | Justification |
|---|---|---|---|
| Frontend Framework | React + TypeScript (`strict: true`) | `CONFIRMED` | Component reuse, strong typing against API contracts, rich accessibility ecosystem |
| Build & Styling | Vite + Tailwind CSS | `PROPOSED` (Vite) / `CONFIRMED` (Tailwind) | Fast HMR, compact mobile-first bundles, consistent 4px/8px spacing tokens |
| Mapping & Tiles | Leaflet + OpenStreetMap | `CONFIRMED` | Lightweight open-source mapping without proprietary vendor lock-in |
| Backend Runtime | Python + FastAPI | `CONFIRMED` | Native Pydantic v2 validation, automatic OpenAPI docs, strong data/graph library support |
| Primary Database | PostgreSQL (16+ recommended) | `CONFIRMED` | ACID transactions, relational integrity, mature indexing |
| Spatial Extension | PostGIS | `CONFIRMED` (justified below) | Meter-accurate proximity snapping (`ST_DWithin`), `GIST` indexing, `LineString` geometries, ingestion bounds validation |
| ORM & Migrations | SQLAlchemy 2.x + GeoAlchemy2 + Alembic | `PROPOSED` | Parameterized queries (SQLi protection), PostGIS type support, versioned schema migrations |
| Multimodal Routing | NetworkX (`MultiDiGraph`) | `PROPOSED` MVP default (`CONFIRMED` stack option) | Ideal for city-scale transit graphs (hundreds–thousands of nodes); supports custom accessibility/cost weights |
| Road/Walk Routing | OSRM (optional external service) | `PROPOSED` optional (`CONFIRMED` stack option) | Adds accurate road/footpath geometry without blocking MVP boot if unavailable |
| AI Integration | Google Gemini API (backend-only) | `CONFIRMED` | Natural-language intent extraction, multilingual phrasing, grounded explanations, report classification |
| Config & Validation | Pydantic v2 + `pydantic-settings` | `PROPOSED` | Fail-fast startup config checks and strict validation of API + Gemini outputs |
| Password Hashing | Argon2id (`argon2-cffi`) or bcrypt | `PROPOSED` | Memory-hard password storage per `FR-15` |
| Rate Limiting | `slowapi` (in-memory MVP) / Redis (scale) | `PROPOSED` | Protects auth, planner, AI, and report submission endpoints |
| Containerization | Docker + Docker Compose | `OPEN DECISION` (`OD-04`) | Standardizes PostGIS setup across Windows/macOS/Linux |
| Version Control | Git + GitHub | `CONFIRMED` | Multi-developer collaboration workflow |

### PostGIS Justification

PostGIS is retained rather than plain float `lat`/`lon` columns because SAARTHI specifically requires:
1. **Accurate radius snapping:** `ST_DWithin(location::geography, point::geography, max_walk_distance_m)` snaps arbitrary origin/destination map pins to nearby stops in meters without brittle planar approximations.
2. **Spatial indexing (`GIST`):** Keeps stop-proximity and map-viewport queries fast as stop density grows.
3. **Route & report geometry:** Native storage and GeoJSON serialization (`ST_AsGeoJSON`) for route `LineString` paths and pinned community disruption reports.
4. **Ingestion QA:** Bounding-box validation against Chhatrapati Sambhajinagar prevents swapped `lat`/`lon` or `(0, 0)` errors during data onboarding ([03-data-strategy.md](03-data-strategy.md)).

---

## 4. High-Level System Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Client Tier (Mobile-First Browser / 360px+)"]
        SPA["React + TypeScript + Tailwind SPA"]
        STATE["UI State & localStorage (A11y Prefs)"]
        LEAF["Leaflet Map Component"]
        APIC["Typed REST Client"]
    end

    subgraph ExternalRead["Browser-External Map Tiles"]
        OSM["OpenStreetMap / Configured Tile Server"]
    end

    subgraph Backend["Application Tier — FastAPI Modular Monolith (/api/v1)"]
        MW["Middleware Pipeline<br/>Request-ID · CORS · Security Headers · Rate Limit · Error Handler"]
        API["REST Routers (Thin Controllers)<br/>health · auth · stops · routes · journeys · assistant · updates · reports · admin"]
        SVC["Domain Services<br/>JourneyOrchestrator · FareService · ExplorerService · ReportService · AnalyticsService"]
        ROUTE["Routing Engine (RoutingProvider)<br/>NetworkX MultiDiGraph + Accessibility Scorer"]
        AIGW["AI Gateway<br/>GeminiAdapter · Prompt Templates · Pydantic Validator · Fallback"]
        CORE["Core Utilities<br/>Settings · Auth/RBAC · Password Hash · Structured Logger"]
        REPO["Data Access Layer<br/>SQLAlchemy 2.x · GeoAlchemy2 · Alembic"]
    end

    subgraph Data["Persistence & File Storage"]
        PG[("PostgreSQL + PostGIS<br/>EPSG:4326 · Provenance · Audit Logs")]
        STORE[("Isolated Upload Storage<br/>Validated Report Images")]
    end

    subgraph ExternalAI["Backend-External Services"]
        GEMINI["Google Gemini API<br/>(Backend-Only Key)"]
        OSRM["OSRM Service<br/>(Optional Foot/Road Geometry)"]
    end

    SPA --> STATE
    SPA --> LEAF
    SPA --> APIC
    LEAF -. "Public tiles + OSM attribution" .-> OSM
    APIC -- "HTTPS JSON / multipart" --> MW
    MW --> API
    API --> CORE
    API --> SVC
    SVC --> ROUTE
    SVC --> AIGW
    SVC --> REPO
    SVC --> STORE
    ROUTE --> REPO
    ROUTE -. "Optional geometry lookup" .-> OSRM
    AIGW -- "Sanitized prompt / timeout 10s" --> GEMINI
    REPO --> PG
```

---

## 5. Frontend Architecture

**Stack:** React, TypeScript (`strict: true`), Tailwind CSS, Leaflet + OpenStreetMap.

### 5.1 Feature-Sliced Organization (`PROPOSED`)
- `app/` — Routing, global error boundary, language & high-contrast theme providers, responsive layout shell (top nav desktop, bottom tab bar mobile `< 768px`).
- `components/` — Reusable accessible primitives (`StatusBadge`, `ModeChip`, `SkipLink`, `AccessibleModal`, `ProvenanceNote`, `DemoFixtureBanner`).
- `features/planner/` (**P0**) — Stop autocomplete, map pin picker, optimization toggles, accessibility filter controls, side-by-side journey comparison, and synchronized text-first step itinerary.
- `features/map/` (**P0**) — Isolated Leaflet wrapper rendering mode-differentiated polylines (color + dash pattern + icon), stop markers, transfer hubs, safe text-escaped popups, and OSM attribution.
- `features/assistant/` (**P1**) — Natural-language input sheet showing editable interpreted preference chips, grounded AI explanation, and calm fallback banner when Gemini is unavailable.
- `features/explorer/` (**P2**) — Paginated stop/route browser with `data_status` and accessibility filters.
- `features/reports/` (**P2**) — Separate *Official/Verified Updates* and *Community Reports* views plus validated report submission form.
- `features/auth/` (**P2**) — Registration, login, profile accessibility preferences.
- `features/admin/` (**P2**) — Role-guarded moderation queue, dataset provenance manager, graph rebuild trigger, and aggregate analytics charts.
- `services/` — Centralized typed `fetch` wrapper attaching auth credentials, parsing the standard error envelope, handling `429 Retry-After`, and propagating `AbortController` cancellations.
- `i18n/` — UI strings keyed by language tag (pending `OD-01`).

### 5.2 Key Frontend Rules
- **Text-first inclusivity:** On mobile (`360px`), default to a **List / Map toggle** showing complete text itineraries independent of map rendering (`FR-09`, `ACC-03`).
- **No frontend secrets:** Only non-secret `VITE_*` variables (`VITE_API_BASE_URL`, `VITE_MAP_TILE_URL`, `VITE_MAP_ATTRIBUTION`).
- **No hardcoded transit facts:** All stops, routes, fares, schedules, and `data_status` values come from `/api/v1`.
- **Client safety:** Forbid `dangerouslySetInnerHTML`; render Leaflet popup content using safe escaped text / DOM nodes rather than raw HTML concatenation.
- **Demo fixture banner:** Whenever the backend returns `demo_fixtures_active: true`, render a persistent non-dismissable notice ([03-data-strategy.md](03-data-strategy.md)).
- **Local preference persistence:** Store anonymous accessibility & high-contrast toggles in `localStorage` (`ACC-04`, pending `OD-08`).

---

## 6. Backend Architecture

**Stack:** Python + FastAPI (modular monolith, `/api/v1` base path).

### 6.1 Strict Layer Boundaries

| Module | Responsibility | Allowed Imports | Forbidden |
|---|---|---|---|
| `api/v1/` | Request parsing, auth dependency checks, HTTP status mapping | `schemas`, `services`, `core` | Raw SQL, NetworkX graph ops, Gemini SDK calls |
| `services/` | Business rules, journey orchestration, fare estimation, report workflow, analytics | `db`, `routing`, `ai`, `schemas`, `core` | HTTP-specific formatting |
| `routing/` | `RoutingProvider` interface, graph build/swap, multi-criteria path search, accessibility scoring | `db` read snapshots, `osrm_client`, pure math | Gemini calls, DB mutations |
| `ai/` | Gemini HTTP adapter, prompt construction, strict Pydantic output validation, fallback handling | `schemas`, `core/settings` | DB writes, routing invention, auth changes |
| `db/` | SQLAlchemy models, PostGIS helpers, session lifecycle, repositories | SQLAlchemy, GeoAlchemy2 | Ranking heuristics, AI prompts |
| `core/` | Typed settings, password hashing, token/session checks, RBAC guards, rate limits, error handlers, structured JSON logging | Stdlib, framework config | Domain business logic |

### 6.2 Core Domain Services
- **`JourneyOrchestrator`:** Validates origin/destination resolution, fetches active disruption warnings, calls `RoutingProvider`, computes fares via `FareService`, calculates worst-case `overall_data_status`, records coarse non-PII search logs, and returns ranked options.
- **`FareService`:** Evaluates DB-stored `fare_rules` (`flat`, `distance_band`, `base_plus_per_km`, `free`) in integer **paise** (`INR`). Returns `null` + `data_status: "unavailable"` when no applicable rule exists—never silently substitutes `₹0`.
- **`ExplorerService`:** Serves paginated stop/route queries, static schedules (only if `verified`/`scheduled`), and provenance metadata.
- **`ReportService`:** Validates report text/coordinates/image attachments, optionally triggers advisory Gemini triage, stores submissions as `pending_review` / `community_reported`, and records moderator/admin review transitions in audit logs.
- **`AnalyticsService`:** Aggregates search volume, coarse origin-destination grid corridors, accessibility filter usage, data coverage gaps, and report counts without exposing PII or exact travel trails (`FR-18`).

---

## 7. Database Architecture

**Engine:** PostgreSQL + PostGIS (`CONFIRMED`). All timestamps stored in UTC (`TIMESTAMPTZ`); all money stored as integer **paise** (`currency CHAR(3) DEFAULT 'INR'`); all public entity keys use `UUID` (`PROPOSED`).

### 7.1 Logical Domain Groups
1. **Provenance & Data Governance:** `data_sources` (tracks `source_type`, `url`, `license`, `default_status`, `is_demo_fixture`, `collected_at`, validity window).
2. **Transit Network & Pricing:** `stops` (`Point, 4326` + tri-state accessibility booleans defaulting to `NULL`), `routes` (`LineString, 4326`), `route_stops` (ordered sequences), `route_schedules` (optional static timetables/headways), `fare_rules`, `stop_transfers`.
3. **Identity & Preferences:** `users` (Argon2id/bcrypt `password_hash`, `role`), `user_preferences` (canonical accessibility flags + language), optional `saved_places` (pending `OD-18`).
4. **Live Advisories & Community:** `transit_updates` (official/verified advisories), `community_reports` (`status`, `data_status`, `ai_classification_json`, opaque `attachment_key`, `reviewed_by`, `expires_at`).
5. **Observability & Analytics:** `journey_search_logs` (coarse spatial grid cell keys only—**no `user_id`, no raw lat/lon, no IP**), `audit_logs` (append-only governance log).

### 7.2 Database Interaction Flow Diagram

```mermaid
flowchart LR
    subgraph App["FastAPI Backend"]
        SVC["Domain Services"]
        GB["Graph Builder<br/>(Startup / Admin Rebuild)"]
        ING["Ingestion / Seed Pipeline<br/>(Offline Script / Admin)"]
        MIG["Alembic Migrations"]
    end

    subgraph Repo["SQLAlchemy + GeoAlchemy2 Session"]
        RO["Read Queries<br/>(ST_DWithin · Filters · Pagination)"]
        TX["Transactional Writes<br/>(ACID · Audit Log)"]
    end

    subgraph PG["PostgreSQL + PostGIS (EPSG:4326)"]
        TRANSIT[("Transit & Provenance Tables<br/>data_sources · stops · routes · route_stops<br/>route_schedules · fare_rules · stop_transfers")]
        USERDB[("Users & Governance Tables<br/>users · user_preferences · audit_logs")]
        COMM[("Updates & Reports Tables<br/>transit_updates · community_reports")]
        LOGS[("Aggregate Analytics<br/>journey_search_logs (no PII)")]
    end

    GRAPH[("In-Memory NetworkX<br/>MultiDiGraph Snapshot")]

    MIG -- "Versioned DDL" --> PG
    ING -- "Validated + Manifested" --> TX
    SVC --> RO
    SVC --> TX
    GB -- "Indexed bulk read" --> RO
    RO --> TRANSIT
    RO --> COMM
    RO --> USERDB
    TX --> USERDB
    TX --> COMM
    TX --> TRANSIT
    TX --> LOGS
    GB -- "Atomic pointer swap" --> GRAPH
    SVC -. "Fast in-memory path search" .-> GRAPH
```

*(Full column-level DDL constraints and indexing live in the dedicated database schema phase.)*

---

## 8. AI / Gemini Integration Architecture

Google Gemini (`CONFIRMED`, backend-only API key) operates strictly as a **language understanding, multilingual communication, explanation, and advisory classification layer**—never as an authoritative transit engine.

### 8.1 Bounded Use Cases

| Use Case | Requirement | Input Sent to Gemini | Strict Output Contract | If Gemini Fails |
|---|---|---|---|---|
| Natural-language journey parsing | `AI-01`, `AI-02` | Sanitized query (`≤ 500` chars), language tag, bounded stop-name hints | `ParsedJourneyIntent` (origin/dest text, optimization, accessibility flags, max walk, confidence, clarifying question) | `assistant_status: "unavailable_fallback"` — manual planner still works |
| Grounded journey explanation | `AI-03`, `AI-04` | Serialized JSON of **backend-computed** options only + language tag | `JourneyExplanation` (summary, pros/cons referencing valid `option_id`s, caveats) | Omit AI summary; display deterministic journey cards unchanged |
| Community report triage | `AI-05` | Sanitized report text + user category hint (no EXIF, no PII) | `ReportClassification` (suggested category, severity, normalized summary, review flag) | Keep report in `pending_review` with user's raw category |

### 8.2 Gemini Integration Flow Diagram

```mermaid
flowchart TD
    IN["Untrusted User Input<br/>(NL Query or Report Text)"] --> SAN["Pre-Processor<br/>Length cap (<=500 / <=1500 chars)<br/>Strip control chars · Rate limit check"]
    SAN --> PROMPT["Prompt Builder<br/>System instruction + Delimited user data<br/>No secrets / no PII / no tools"]
    PROMPT --> CALL{"Gemini API Call<br/>(Backend-Only Key · Timeout 10s)"}

    CALL -- "Timeout / 429 / 5xx / Disabled" --> FB["Graceful Fallback<br/>unavailable_fallback"]
    CALL -- "Raw Response" --> PARSE["Strict Pydantic v2 Validator<br/>Check JSON · Enums · Bounds · extra=forbid"]

    PARSE -- "Invalid Schema / Injection Artifact" --> REJ["Fail Closed<br/>validation_rejected + Security Log"]
    PARSE -- "Valid Structure" --> CHECK{"Allowlist & Grounding Check"}

    CHECK -- "Intent: Verify stop exists in DB" --> DET["Pass Typed Request to<br/>Deterministic JourneyOrchestrator"]
    CHECK -- "Explanation: Verify option_id exists" --> ATT["Attach Grounded Summary<br/>Alongside Authoritative Cards"]
    CHECK -- "Triage: Advisory Metadata Only" --> TRI["Store ai_classification_json<br/>Keep status=pending_review"]

    DET --> OUT["Authoritative Response + Provenance"]
    ATT --> OUT
    TRI --> OUT
    FB --> OUT
    REJ --> OUT
```

### 8.3 Hard AI Guardrails
- Gemini has **zero** access to SQL, filesystem, auth tokens, or admin mutations.
- Configurable model name via `GEMINI_MODEL` env var (never hardcoded across modules).
- Any numeric fare, time, or transfer value displayed in primary journey cards originates strictly from backend computation.
- Community report classifications **never** auto-promote `data_status` to `verified`.

---

## 9. Journey-Planning and Routing Architecture

### 9.1 `RoutingProvider` Abstraction (`PROPOSED`)
Decoupling routing behind an interface allows starting lean while keeping future OSRM/RAPTOR upgrades straightforward:

- **MVP Implementation — `NetworkXMultimodalRouter` (`PROPOSED`):**
  - Builds an in-memory directed multigraph (`networkx.MultiDiGraph`) from active PostgreSQL transit records at startup.
  - **Atomic graph swap:** When an admin updates transit data or triggers rebuild, a new graph is built in the background and swapped via atomic reference replacement so in-flight requests never read half-built state.
  - **Nodes:** Active transit stops plus ephemeral origin/destination virtual nodes snapped via PostGIS `ST_DWithin` within `max_walk_distance_m`.
  - **Edges:**
    - `transit` edges (consecutive `route_stops` carrying mode, segment duration range, route/fare reference, `data_status`, and tri-state accessibility flags).
    - `walk_transfer` edges between nearby stops (`≤ transfer_radius_m`, e.g., `400 m`).
    - Optional `auto_connector` edges only when enabled and backed by explicit `estimated` rules (`OD-11`).

### 9.2 Multi-Criteria Scoring & Accessibility Rules
- Supports five optimization modes (`FR-02`): `fastest`, `cheapest`, `fewest_transfers`, `most_accessible`, `balanced`.
- Generates diverse candidate paths (e.g., weighted Dijkstra variants / k-shortest simple paths) and deduplicates near-identical itineraries.
- **Tri-State Accessibility Handling (`ACC-02`):**
  - `true` (confirmed accessible): allowed with no penalty.
  - `false` (confirmed inaccessible): **excluded** when `wheelchair_accessible = true`; penalized under `step_free_preferred = true`.
  - `NULL` (`unavailable`): **never silently treated as accessible**. When strict wheelchair mode is active, unknown segments are either excluded or explicitly separated with a prominent `"unverified"` warning depending on whether verified alternatives exist.
- **Reduced Walking:** Enforces `max_walk_distance_m` ceiling and increases walk-edge cost weight.
- **Honest Empty State (`FR-04`):** If no path satisfies active constraints, return `status: "no_route_found"` with an actionable explanation—never fabricate a synthetic path.

### 9.3 Optional OSRM Integration (`OD-14`)
- When `OSRM_BASE_URL` is configured and reachable, `OSRMClient` enhances walk/road leg geometry and distance estimates.
- When unset or unreachable, routing falls back automatically to Haversine × configurable detour factor and marks leg timing `estimated` with an assumption disclaimer.

---

## 10. Map and Geospatial Architecture

- **Coordinate Standard (`PROPOSED`):** WGS 84 (`EPSG:4326`) across PostGIS, GeoJSON RFC 7946 (`[lon, lat]`), and explicit JSON `{ "lat", "lon" }` objects to prevent axis-order bugs.
- **Display Layer:** Leaflet renders interactive OpenStreetMap tiles (configurable via `VITE_MAP_TILE_URL` to mitigate public tile throttling — `OD-12`), always displaying required `© OpenStreetMap contributors` attribution (`NFR-10`).
- **Mode & Accessibility Visualization:** Polylines distinguish modes with **color + dash pattern + icon + text legend** (e.g., dashed line for `walk`, solid weighted line for bus/rail). Transfer points render as distinct accessible markers.
- **Synchronized View:** Selecting a journey card highlights its geometry and calls `fitBounds`; clicking stops in the Explorer focuses the map and shows provenance details.
- **Resilience:** If external map tiles fail to load, the map container shows a calm fallback message while the synchronized text itinerary remains fully usable.

---

## 11. Data Ingestion and Management

No verified local datasets are bundled yet. All data onboarding follows the controlled pipeline defined in [03-data-strategy.md](03-data-strategy.md):

1. **Manifest first:** Register source name, `source_type`, license, URL, `default_status`, `is_demo_fixture`, and `collected_at`.
2. **Schema & CRS validation:** Reject out-of-bounds coordinates (Chhatrapati Sambhajinagar bbox), swapped `lat`/`lon`, negative durations/fares, `fare_max_paise < fare_min_paise`, and orphan foreign keys.
3. **Null-safe accessibility:** Missing accessibility fields persist strictly as `NULL` (`unavailable`).
4. **Duplicate detection:** Flag stops within configurable radius (e.g., `15 m`) for human review.
5. **Staging → Approval → Import:** Idempotent scripts load validated records inside a transaction, log an `audit_logs` entry, and trigger NetworkX graph rebuild.
6. **Fixture isolation:** Synthetic test graphs live exclusively in `backend/tests/fixtures/`. Illustrative hackathon demo seeds (if needed while awaiting official data) require `ENABLE_DEMO_FIXTURES=true` and trigger the persistent UI notice banner.

---

## 12. Authentication and Authorization

### 12.1 Role Model (`user_role`, aligned with [02-requirements.md](02-requirements.md))

| Role | Access Scope | Stored in DB? |
|---|---|---|
| `anonymous` | Public search, deterministic planner, Explorer, public updates, rate-limited AI assistant | No (runtime state) |
| `commuter` | All public features + saved preferences + submit community reports (`OD-06`) + view own submissions | Yes |
| `moderator` | `commuter` + review/verify/resolve/reject community reports + publish official updates | Yes |
| `admin` | Full governance: manage stops/routes/fares/data sources, rebuild routing graph, view aggregate analytics | Yes |

### 12.2 Authentication & RBAC Mechanism (`PROPOSED` pending `OD-07`)
- **Passwords:** Argon2id (`argon2-cffi`) or bcrypt; minimum 10-character policy; generic invalid-credential responses to prevent email enumeration.
- **Session / Token (`OD-07`):** Choose between (A) `HttpOnly`, `Secure`, `SameSite=Lax` cookies + CSRF token header (recommended for SPA), or (B) short-lived JWT Bearer access token (`≤ 15 min`) + hashed refresh token rotation.
- **Server-side enforcement:** Every protected endpoint applies FastAPI dependency guards (e.g., `require_role("moderator", "admin")`). Client-side menu hiding is purely UX, never security.
- **Bootstrap:** Initial admin account created via controlled CLI/env seed script—never hardcoded credentials.

---

## 13. API Communication Flow

- **Base Path:** `/api/v1` over HTTPS JSON (`multipart/form-data` exclusively for optional report image uploads).
- **Standard Error Envelope:** Uniform JSON structure `{ "error": { "code", "message", "details", "request_id" } }` with `X-Request-ID` returned on every response.
- **Pagination:** `limit` (default `20`, max `100`) and `offset` returning `{ items, total, limit, offset }`.
- **Money & Time:** Integer paise + `currency: "INR"`; ISO 8601 UTC strings (`Z`) displayed in `Asia/Kolkata` (IST).
- **Core Endpoint Groups:**
  - `/health/live`, `/health/ready`
  - `/auth/*` (`register`, `login`, `logout`, `me`, `me/preferences`)
  - `/stops/search`, `/stops/nearby`, `/stops/{stop_id}`
  - `/routes`, `/routes/{route_id}`
  - `/journeys/plan` (**P0**)
  - `/assistant/plan`, `/assistant/explain` (**P1**)
  - `/updates`, `/reports`, `/reports/mine` (**P2**)
  - `/admin/*` (report moderation, data sources, stop/route CRUD, graph rebuild, analytics summary — **P2**)
- **CORS:** Explicit allowlist via `CORS_ALLOWED_ORIGINS` (never `*` with credentials).

---

## 14. Journey-Planning Request Lifecycle

```mermaid
sequenceDiagram
    actor Commuter
    participant UI as React Planner UI
    participant MW as FastAPI Middleware
    participant AI as Gemini Gateway (Optional)
    participant ORCH as JourneyOrchestrator
    participant DB as PostgreSQL + PostGIS
    participant GRAPH as NetworkX Router
    participant FARE as FareService

    Commuter->>UI: Enter origin, destination, A11y filters (or NL query)
    UI->>MW: POST /api/v1/journeys/plan (or /assistant/plan)
    MW->>MW: Assign X-Request-ID, rate limit, CORS, validate schema

    opt Natural-language request (/assistant/plan)
        MW->>AI: Sanitized query + stop hints
        AI-->>MW: Pydantic-validated ParsedJourneyIntent (or fallback)
    end

    MW->>ORCH: Validated JourneySearchRequest
    ORCH->>DB: Resolve stop IDs / ST_DWithin pin snapping + active alerts
    DB-->>ORCH: Candidate stops, accessibility flags, alert context

    ORCH->>GRAPH: Multi-criteria constrained path search
    GRAPH-->>ORCH: Diverse candidate leg sequences
    ORCH->>FARE: Compute fare ranges (INR paise) from fare_rules
    FARE-->>ORCH: Fare bands + fare data_status

    ORCH->>ORCH: Compute overall_data_status rollup & A11y warnings
    ORCH->>DB: Write coarse non-PII journey_search_logs entry

    opt Grounded AI explanation requested
        ORCH->>AI: Serialized computed journeys JSON only
        AI-->>ORCH: Validated explanation referencing option_ids (or omit)
    end

    ORCH-->>MW: Structured JourneyPlanResponse (provenance + demo flag)
    MW-->>UI: 200 OK JSON + X-Request-ID
    UI-->>Commuter: Accessible cards + Leaflet map + comparison + text steps
```

---

## 15. Error Handling and Fallback Mechanisms

| Failure Scenario | System Behavior | User-Facing Result |
|---|---|---|
| Invalid / malformed request | FastAPI/Pydantic returns `422 VALIDATION_ERROR` | Clear inline field error message |
| No route found / strict filter excludes all paths | Returns `200 OK` with `status: "no_route_found"`, `options: []` | Actionable hint (e.g., option to relax unverified-stop exclusion) |
| Missing schedule or fare rule | Returns `null` value with `data_status: "unavailable"` | Displays *"Schedule unavailable"* / *"Fare unavailable"* (never `₹0` or guess) |
| Gemini timeout / `429` / outage / invalid JSON | Fails closed inside `ai/` (`unavailable_fallback` / `validation_rejected`) | Calm banner; deterministic form planner remains 100% functional |
| OSRM unreachable or unset | Automatic fallback to Haversine × detour factor | Leg displays `data_status: "estimated"` + detour note |
| Map tile server throttled / offline | Leaflet error fallback state | Synchronized text-based itinerary remains completely usable |
| PostgreSQL unavailable | `/health/ready` returns `503`; API returns `503 SERVICE_UNAVAILABLE` | Concise retry message; zero stack trace leaked |
| Rate limit hit | Returns `429 RATE_LIMITED` with `Retry-After` header | Polite wait-and-retry notice |
| Unexpected internal exception | Global handler logs full trace server-side with `request_id` | Generic `500 INTERNAL_ERROR` with `request_id` only |

---

## 16. Scalability and Performance Considerations

| Dimension | MVP Target (`PROPOSED`) | Design Approach | Future Scale Path |
|---|---|---|---|
| Routing Latency | P95 `< 800 ms` (`NFR-01`) | In-memory NetworkX graph built once and reused across requests | Dedicated routing worker / C++-backed RAPTOR or OSRM/OTP if regional scale demands |
| Spatial Queries | Indexed stop snapping | PostGIS `GIST` index on `stops.location`, `pg_trgm` (`OD-16`) for fuzzy text search | Read replicas for heavy read traffic |
| AI Latency & Cost | P95 `< 6 s`, hard timeout `10 s` | Short bounded prompts, per-IP rate limits, `include_explanation` toggle | Response caching for identical stop-pair explanations; daily quota circuit breaker |
| Multi-Worker Graph Sync | Single backend worker sufficient for hackathon | Atomic in-memory graph swap on `/admin/routing/rebuild` | DB `graph_version` polling or Redis pub/sub (`OD-15`) |
| Mobile Bandwidth | Fast on unstable 3G/4G networks | Compact JSON, paginated Explorer/Updates, lazy-loaded secondary routes | Static CDN caching, HTTP compression (gzip/brotli) |

---

## 17. Security Considerations

1. **Secrets isolation:** `GEMINI_API_KEY`, `JWT_SECRET_KEY`, and `DATABASE_URL` live strictly in backend env vars—never in Git, logs, or `VITE_*` client vars.
2. **Input & injection safety:** Parameterized SQLAlchemy ORM queries (no string-interpolated SQL), Pydantic `extra="forbid"`, React auto-escaping, no `dangerouslySetInnerHTML`, and safe Leaflet popup rendering.
3. **Upload hardening:** Community report images restricted to `.jpg`/`.jpeg`/`.png`/`.webp`, `≤ 5 MB`, magic-byte verified, opaque UUID storage key, optional EXIF GPS stripping, served with `X-Content-Type-Options: nosniff`.
4. **AI safety:** Query length caps, system/user prompt separation, zero tool/DB write access, strict output schema validation, and rate limiting against quota abuse.
5. **Security headers & CORS:** `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, tuned `CSP`, production `HSTS`, and explicit `CORS_ALLOWED_ORIGINS`.
6. **Privacy:** Zero raw GPS movement trails, no `user_id` or IP in `journey_search_logs`, and client-only geolocation requested strictly on user gesture.
7. **Honest posture:** Security controls significantly reduce risk, though no software system can be guaranteed completely unhackable.

---

## 18. Deployment Architecture (`PROPOSED` pending `OD-03`)

```mermaid
flowchart LR
    USER["Commuter Browser<br/>(Mobile / Desktop)"] -->|HTTPS| CDN["Static Host / CDN<br/>(Built React dist/)"]
    USER -->|HTTPS /api/v1| PROXY["Reverse Proxy / TLS<br/>(Security Headers + Rate Limit)"]
    PROXY --> API["FastAPI Container<br/>(Stateless App + In-Memory Graph)"]
    API --> PG[("Managed PostgreSQL<br/>+ PostGIS")]
    API --> OBJ[("Persistent / Object Storage<br/>(Report Uploads)")]
    API --> GEM["Google Gemini API"]
    API -.-> OSRM["Optional OSRM Container"]
    CDN -.tiles.-> OSM["OSM / Tile Provider"]
```

- **Local Development:** Optional `docker-compose.yml` running `postgis/postgis` (+ backend, frontend, and optional OSRM profile).
- **Production / Demo Target:** Stateless FastAPI container behind HTTPS reverse proxy, managed PostgreSQL + PostGIS, static CDN for built frontend assets, and persistent isolated storage for validated uploads. Specific vendor/platform remains open (`OD-03`).
- **Operational Probes:** `/api/v1/health/live` (process alive) and `/api/v1/health/ready` (DB + PostGIS + routing graph loaded, non-fatal flags for Gemini/OSRM).

---

## 19. Proposed Folder Structure (`PROPOSED`)

```text
saarthi-urban-mobility/
├── .env.example                 # Placeholder env vars (never real secrets)
├── .gitignore                   # Expand for Node/Vite, uploads, OS files before Phase 6
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── docker-compose.yml           # Local PostGIS + backend + frontend (+ optional OSRM)
├── docs/                        # Phase 1–12 documentation
├── data/
│   ├── manifests/               # Source provenance manifests
│   ├── seeds/                   # Idempotent seed scripts (demo fixtures env-gated)
│   └── scripts/                 # Validation & PostGIS ingestion tooling
├── backend/
│   ├── pyproject.toml           # Dependencies, Ruff, mypy, pytest
│   ├── alembic.ini
│   ├── migrations/              # Versioned Alembic DDL migrations
│   ├── app/
│   │   ├── main.py              # FastAPI factory, lifespan, middleware
│   │   ├── core/                # settings, security, errors, logging, rate_limit
│   │   ├── db/                  # session, base, models, repositories
│   │   ├── schemas/             # Pydantic v2 request/response & AI schemas
│   │   ├── api/v1/              # Thin routers by domain resource
│   │   ├── services/            # Orchestration, fare, explorer, reports, analytics
│   │   ├── routing/             # interface, graph_builder, networkx_router, osrm_client, scoring
│   │   └── ai/                  # gemini_client, prompts, validators, fallback
│   └── tests/
│       ├── unit/
│       ├── integration/
│       ├── security/
│       └── fixtures/            # Synthetic test-only transit graphs
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── tsconfig.json
    ├── index.html
    └── src/
        ├── app/                 # Router, providers, responsive shell
        ├── components/          # Accessible shared UI primitives
        ├── features/            # planner, map, assistant, explorer, reports, auth, admin
        ├── services/            # Typed REST API client
        ├── types/               # Shared TS DTOs & enums
        ├── i18n/                # Localized dictionaries (pending OD-01)
        └── styles/              # Tailwind & high-contrast theme tokens
```

---

## 20. Architectural Decisions and Open Questions

### 20.1 Decision Log

| Decision | Status | Rationale |
|---|---|---|
| Modular monolith for MVP | `PROPOSED` | Lowest operational overhead while keeping module extraction possible |
| React + TS + Tailwind + Leaflet/OSM | `CONFIRMED` | Approved stack balancing usability, mapping, and accessibility |
| Python + FastAPI + PostgreSQL + PostGIS | `CONFIRMED` | Strong validation, OpenAPI, and geospatial capabilities |
| NetworkX as default MVP multimodal router | `PROPOSED` | Matches city-scale graph size without requiring OSRM setup day one |
| OSRM optional for road/walk geometry | `PROPOSED` | Improves geometry when deployed; never blocks MVP boot |
| Gemini strictly backend-only & non-authoritative | `CONFIRMED` | Eliminates secret leaks and invented route/fare risks |
| Integer paise (`INR`) & UTC `TIMESTAMPTZ` | `PROPOSED` | Prevents rounding bugs and timezone ambiguity |
| Tri-state accessibility (`true`/`false`/`NULL`) | `CONFIRMED` | Guarantees unknown data is never misrepresented as accessible |
| Privacy-preserving coarse analytics logs | `PROPOSED` | Satisfies `FR-18` without storing personal movement trails |

### 20.2 Open Architectural Questions

| ID | Question | Impact | Source |
|---|---|---|---|
| `OD-01` | MVP language set (`EN` vs. `EN/MR` vs. `EN/MR/HI`) | Font loading, i18n dictionaries, `name_localized`, Gemini prompt language | [01](01-project-overview.md), [02](02-requirements.md) |
| `OD-02` | Real Chhatrapati Sambhajinagar datasets available vs. flagged demo fixtures | Ingestion pipeline format (GTFS vs. CSV/GeoJSON) | [01](01-project-overview.md), [03](03-data-strategy.md) |
| `OD-03` | Demo/production hosting platform | Reverse proxy, TLS, upload storage backend, DB hosting | [01](01-project-overview.md) |
| `OD-04` | Require Docker Compose for local PostGIS or support native install? | Developer onboarding docs and scripts | [01](01-project-overview.md) |
| `OD-06` | Require login on community report submission vs. guest rate-limited posts? | Auth guard & anti-spam controls on `POST /reports` | [02](02-requirements.md) |
| `OD-07` | SPA auth mechanism (`HttpOnly` cookie + CSRF vs. JWT Bearer + refresh) | Middleware, CSRF protection, CORS config | [02](02-requirements.md) |
| `OD-08` | Guest saved preferences (`localStorage` vs. anonymous token) | Frontend state persistence | [02](02-requirements.md) |
| `OD-10` | Model `rail` as transfer hub stop(s) only or station-to-station links? | Routing graph node/edge topology | [03](03-data-strategy.md) |
| `OD-11` | Fare basis for `auto_rickshaw` / `shared_auto` once verified | `fare_rules` parameters & `auto_connector` graph edges | [03](03-data-strategy.md) |
| `OD-12` | Backup OSM-compatible tile provider | Prevents throttled maps during demo | [03](03-data-strategy.md) |
| `OD-14` | Include OSRM container in MVP or defer post-MVP? | `docker-compose.yml` RAM/setup requirements | New / Architectural |
| `OD-15` | Graph refresh strategy if scaling to multiple backend workers | In-memory swap vs. `graph_version` polling / Redis pub-sub | New / Architectural |
| `OD-16` | Enable PostgreSQL `pg_trgm` extension for fuzzy stop search? | Stop autocomplete typo tolerance | New / Architectural |
| `OD-18` | Include `saved_places` CRUD in MVP or defer post-hackathon? | Schema & API surface scope | New / Architectural |
