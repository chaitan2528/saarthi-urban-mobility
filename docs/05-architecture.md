# 05 — System Architecture

> **Document Status:** Baseline Blueprint (Phase 4)  
> **Depends On:** [01-project-overview.md](01-project-overview.md), [02-requirements.md](02-requirements.md), [03-data-strategy.md](03-data-strategy.md)  
> **Related Docs:** [06-database-schema.md](06-database-schema.md), [07-api-spec.md](07-api-spec.md), [08-security-and-privacy.md](08-security-and-privacy.md), [09-testing-strategy.md](09-testing-strategy.md)

---

## 1. Architectural Style Decision

- **Decision (`PROPOSED`):** **Modular Monolith** for the initial MVP (one FastAPI backend service, one React/Vite SPA frontend, one PostgreSQL + PostGIS database, and an optional external OSRM routing service).
- **Rationale:**
  - Minimizes deployment, networking, and debugging complexity during a hackathon.
  - Preserves clean domain boundaries (`api`, `services`, `routing`, `ai`, `db`, `core`) so any module (e.g., routing engine or AI gateway) can be extracted later if real traffic warrants it.
  - Avoids distributed-transaction bugs and duplicated schemas.

---

## 2. High-Level System Diagram

```mermaid
flowchart TB
    subgraph Client["Frontend SPA (React + TypeScript + Tailwind + Leaflet)"]
        UI["Accessible UI & Feature Modules"]
        MAP["Leaflet Map + OSM Tiles"]
        API_CLIENT["Typed REST Client"]
    end

    subgraph Backend["FastAPI Modular Monolith (/api/v1)"]
        MW["Middleware: Request ID, CORS, Security Headers, Rate Limit"]
        ROUTERS["API Routers (auth, stops, journeys, assistant, reports, admin)"]
        SERVICES["Domain Services (JourneyOrchestrator, FareService, ReportService, AnalyticsService)"]
        ROUTING["Routing Engine (RoutingProvider: NetworkX Graph + Optional OSRM Client)"]
        AI["AI Gateway (GeminiAdapter + Prompt Builder + Pydantic Validator)"]
        CORE["Core (Config, Auth/JWT, Password Hash, Errors, Logging)"]
        DB_LAYER["Repository / SQLAlchemy ORM + Alembic Migrations"]
    end

    subgraph External["Data & External Services"]
        PG[(PostgreSQL + PostGIS)]
        GEMINI["Google Gemini API"]
        OSRM["OSRM Server (Optional)"]
        OSM["OpenStreetMap Tile Provider"]
        FILES["Local/Object Storage (Validated Report Uploads)"]
    end

    UI --> API_CLIENT
    MAP -.tiles.-> OSM
    API_CLIENT -->|HTTPS JSON| MW
    MW --> ROUTERS
    ROUTERS --> SERVICES
    ROUTERS --> CORE
    SERVICES --> ROUTING
    SERVICES --> AI
    SERVICES --> DB_LAYER
    SERVICES --> FILES
    ROUTING --> DB_LAYER
    ROUTING -.optional road/walk geometry.-> OSRM
    AI -->|Backend-only API Key| GEMINI
    DB_LAYER --> PG
```

---

## 3. Planned Repository Layout (`PROPOSED`)

```text
saarthi-urban-mobility/
├── .env.example                 # Placeholder env vars (never real secrets)
├── .gitignore                   # To be expanded for Node/OS/data before Phase 6
├── README.md                    # Project landing doc & index
├── CONTRIBUTING.md              # Git & team collaboration rules
├── SECURITY.md                  # Security & disclosure policy
├── docker-compose.yml           # Local PostGIS + backend + frontend (+ optional OSRM)
├── docs/                        # Phase 1–12 engineering blueprints
├── data/
│   ├── manifests/               # Provenance JSON manifests for onboarded datasets
│   ├── seeds/                   # Curated seed scripts (demo fixtures gated by flag)
│   └── scripts/                 # Validation & PostGIS import tooling
├── backend/
│   ├── pyproject.toml           # Dependencies, Ruff, mypy, pytest config
│   ├── alembic.ini
│   ├── migrations/              # Alembic database migrations
│   ├── app/
│   │   ├── main.py              # FastAPI app factory, lifespan, middleware
│   │   ├── core/                # settings.py, security.py, errors.py, logging.py, rate_limit.py
│   │   ├── db/                  # session.py, base.py, models/
│   │   ├── schemas/             # Pydantic v2 DTOs & AI output contracts
│   │   ├── api/v1/              # Thin routers: health, auth, stops, routes, journeys, assistant, updates, reports, admin
│   │   ├── services/            # journey_service, fare_service, explorer_service, report_service, analytics_service
│   │   ├── routing/             # interface.py, graph_builder.py, networkx_router.py, osrm_client.py, scoring.py
│   │   └── ai/                  # gemini_client.py, prompts.py, validators.py, fallback.py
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
        ├── app/                 # Router, providers, layout shell
        ├── components/          # Accessible primitives (StatusBadge, ModeChip, SkipLink, ErrorBoundary)
        ├── features/
        │   ├── planner/         # Core journey planner, filters, comparison, step itinerary (P0)
        │   ├── map/             # Leaflet wrapper, markers, polylines, legend (P0)
        │   ├── assistant/       # Gemini NL assistant sheet (P1)
        │   ├── explorer/        # Stops & routes explorer (P2)
        │   ├── reports/         # Updates feed & report submission (P2)
        │   ├── auth/            # Login, register, profile preferences (P2)
        │   └── admin/           # Moderation, data provenance, analytics (P2)
        ├── services/            # Typed fetch wrapper, API modules
        ├── types/               # Shared TS interfaces matching OpenAPI
        ├── i18n/                # Localization dictionaries (pending OD-01)
        └── styles/              # Tailwind config & high-contrast theme tokens
```

---

## 4. Module Boundaries & Responsibilities

| Layer | Allowed Dependencies | Forbidden Responsibilities |
|---|---|---|
| `api/v1/*` (Routers) | `schemas`, `services`, `core` (auth/deps) | No raw SQL, no NetworkX logic, no Gemini SDK calls |
| `services/*` | `db/models`, `routing`, `ai`, `schemas`, `core` | No HTTP response formatting concerns |
| `routing/*` | `db` read snapshots, `osrm_client`, pure math | No Gemini calls, no mutation of DB state |
| `ai/*` | Gemini SDK, `schemas`, `core/settings` | No DB writes, no route/fare invention, no direct client exposure |
| `db/*` | SQLAlchemy, GeoAlchemy2, PostgreSQL | No business ranking or AI logic |
| `frontend/src/features/*` | `services/*`, `components/*`, `types/*` | No hardcoded transit routes/fares, no API keys, no client-side RBAC as sole guard |

---

## 5. Core Journey Planning & AI Guardrail Sequence

```mermaid
sequenceDiagram
    actor User
    participant UI as React Planner
    participant API as FastAPI /api/v1
    participant AI as Gemini Gateway
    participant VAL as Pydantic Validator
    participant SVC as Journey Orchestrator
    participant ENG as NetworkX Router + FareService
    participant DB as PostgreSQL + PostGIS

    User->>UI: Enter NL request (optional)
    UI->>API: POST /api/v1/assistant/plan
    API->>AI: Parse query + language + bounded stop hints
    AI-->>API: Raw JSON intent candidate
    API->>VAL: Validate enums, bounds, stop existence
    alt Validation fails or Gemini unavailable
        VAL-->>API: Reject / fallback notice
        API-->>UI: 200 structured fallback (use manual planner)
    else Valid intent
        VAL-->>SVC: Typed JourneySearchRequest
        SVC->>ENG: Compute candidate multimodal paths
        ENG->>DB: Read stops / routes / fare rules / active alerts
        DB-->>ENG: Records + provenance metadata
        ENG-->>SVC: Ranked deterministic journeys + data_status
        SVC->>AI: Optional: explain ONLY provided journey JSON
        AI-->>SVC: Grounded plain-language summary (timeout-guarded)
        SVC-->>API: Authoritative journeys + optional explanation
        API-->>UI: JSON response (no secrets, provenance intact)
        UI-->>User: Cards + Map + Accessible Steps
    end
```

---

## 6. Routing Engine Design (`PROPOSED`)

### 6.1 Provider Abstraction
Define a `RoutingProvider` interface so the backend stays decoupled from the underlying engine:

- **Default MVP (`NetworkXMultimodalRouter`):**
  - Builds an in-memory directed multigraph (`networkx.MultiDiGraph`) from PostgreSQL transit records at startup and refreshes on admin dataset updates (atomic reference swap to avoid mid-request torn graphs).
  - **Nodes:** Transit stops + virtual temporary origin/destination nodes snapped to nearby stops within `max_walk_distance_m` via PostGIS `ST_DWithin`.
  - **Edges:**
    - `transit` edges (route segments between consecutive stops with mode, duration range, fare rule ref, `data_status`, accessibility flags).
    - `walk_transfer` edges between nearby stops (`≤ transfer_radius_m`, e.g., `400 m`).
    - Optional `auto_connector` edges if enabled and configured via fare/speed assumptions (always flagged `estimated`).
  - **Multi-criteria search:** Run constrained weighted shortest-path variants (e.g., Dijkstra / Yen's k-shortest simple paths) with mode-specific cost functions for `fastest`, `cheapest`, `fewest_transfers`, `most_accessible`, and `balanced`.
  - **Accessibility enforcement:**
    - When `wheelchair_accessible = true`: exclude edges/stops where accessibility is explicitly `false`; assign configurable warning flag and penalty when accessibility is `NULL` (`unavailable`), and report whether the result is strictly confirmed or unverified.
    - When `reduced_walking = true`: increase walk-edge cost weight and enforce `max_walk_distance_m`.
  - **Deduplication:** Filter near-identical itineraries so commuters get genuinely diverse options.

- **Optional Enhancement (`OSRMClient`):**
  - Used only for accurate road/footpath geometry and walk/road distance estimates (never required for MVP boot).
  - Controlled by `OSRM_BASE_URL`; when unset or unreachable, falls back to Haversine × detour factor (explicitly tagged `estimated`).

### 6.2 Fare Estimation Strategy
- Computed exclusively in `FareService` from database `fare_rules`.
- Supported rule types (`PROPOSED`):
  - `flat`: Fixed fare per boarding.
  - `distance_band`: Min/max slab lookup by leg distance in meters.
  - `base_plus_per_km`: Base fare + per-km rate (supports min/max variance band).
  - `free`: Explicit zero-cost legs (`walk`).
- Transfer policy: If no verified through-ticket rule exists, consecutive transit boardings sum independently (and the response notes this assumption).
- Missing rule: Returns `min_paise: null, max_paise: null, data_status: "unavailable"`.

---

## 7. Gemini AI Integration Architecture

| Use Case | Input to Gemini | Output Schema (Pydantic-Validated) | Failure Mode |
|---|---|---|---|
| NL Intent Parsing | Sanitized user query (length-capped), requested language, top stop candidate names | `ParsedJourneyIntent` (origin text, destination text, optimization goal, accessibility flags, max walk, departure window, confidence, clarifying question) | Return structured fallback asking user to pick stops manually |
| Journey Explanation | Serialized **backend-computed** journey objects only + language tag | `JourneyExplanation` (short summary, per-option pros/cons referencing option IDs, caveat reminders) | Omit AI summary; display authoritative cards normally |
| Report Classification | Sanitized report text + user-selected hint (no image EXIF, no PII) | `ReportClassification` (suggested category, severity `low/medium/high`, short normalized summary, needs_urgent_review flag) | Store report as `pending_review` with user's raw category |

### Guardrails
- **System prompt isolation:** Treat user text strictly as untrusted data delimited separately from instructions.
- **No tool/DB write access:** Gemini cannot invoke SQL, modify routes, or bypass RBAC.
- **Numeric consistency check:** Backend verifies any mentioned journey option ID exists in the computed result; discards/replaces mismatched text.
- **Configurable model:** Use `GEMINI_MODEL` environment variable (do not hardcode transient model strings across code).
- **Timeouts & quotas:** Hard HTTP timeout (`PROPOSED`: `10s`), per-IP/user rate limits on `/api/v1/assistant/*`, and daily token/request budget cap.

---

## 8. Error Handling, Configuration & Observability

- **Centralized error handling:** FastAPI exception handlers convert validation, domain, auth, rate-limit, and unexpected errors into one uniform JSON envelope (see [07-api-spec.md](07-api-spec.md)). Stack traces never leak when `APP_ENV=production`.
- **Environment-based config:** `pydantic-settings` loads and validates all settings at startup; missing mandatory variables fail fast with clear error messages (without printing secret values).
- **Structured logging:** JSON logs include `timestamp`, `level`, `request_id`, `method`, `path`, `status_code`, `duration_ms`. Redact `Authorization`, `Cookie`, passwords, tokens, and API keys.
- **Health endpoints:**
  - `GET /api/v1/health/live` — process liveness.
  - `GET /api/v1/health/ready` — DB + PostGIS connectivity + routing graph loaded status (plus non-fatal Gemini/OSRM config flags).

---

## 9. Deployment Topology (`PROPOSED` — Phase 12)

- **Local Development:** `docker-compose.yml` running `postgis/postgis` (+ backend & frontend dev servers or containers). Optional OSRM profile.
- **Production / Demo Deployment:** Stateless FastAPI container behind HTTPS reverse proxy, managed PostgreSQL with PostGIS, static CDN/host for built React `dist/`, persistent object storage (or mounted volume) for validated uploads. Details depend on `OD-03`.

---

## 10. Open Decisions

| ID | Topic | Options | Status |
|---|---|---|---|
| `OD-03` | Hosting target for live demo | Local Docker vs. cloud PaaS (separate frontend/backend/DB) | `OPEN DECISION` |
| `OD-04` | Local PostgreSQL/PostGIS setup | Docker Compose mandatory vs. native installer support | `OPEN DECISION` |
| `OD-14` | Enable OSRM in MVP? | Skip initially (NetworkX + Haversine detour factor) vs. include OSM extract in OSRM container | `OPEN DECISION` |
| `OD-15` | Graph refresh trigger in multi-worker prod | Single worker in MVP vs. DB `graph_version` polling / Redis pub-sub later | `OPEN DECISION` |
