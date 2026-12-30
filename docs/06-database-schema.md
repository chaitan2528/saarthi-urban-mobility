# 06 — Database Design & PostGIS Schema

> **Document Status:** Baseline Blueprint (Phase 5)  
> **Depends On:** [02-requirements.md](02-requirements.md), [03-data-strategy.md](03-data-strategy.md), [05-architecture.md](05-architecture.md)  
> **Related Docs:** [07-api-spec.md](07-api-spec.md), [08-security-and-privacy.md](08-security-and-privacy.md)

---

## 1. Engine, Extensions & Conventions

- **Database (`CONFIRMED`):** PostgreSQL (recommended `16+`) with **PostGIS** extension (`postgis`).
- **ORM / Migrations (`PROPOSED`):** SQLAlchemy 2.x + GeoAlchemy2 + Alembic (forward & rollback migrations).
- **Primary Keys (`PROPOSED`):** `UUID` (`gen_random_uuid()`) for public-facing entities to avoid sequential ID enumeration.
- **Coordinate Reference System (`PROPOSED`):**
  - Store spatial columns as `GEOMETRY(Point, 4326)` / `GEOMETRY(LineString, 4326)` (WGS 84, `lon/lat` ordering per PostGIS standard).
  - Use `ST_DWithin(geom::geography, point::geography, radius_m)` for accurate meter-based proximity queries.
- **Timestamps (`PROPOSED`):** `TIMESTAMPTZ` stored in UTC (`created_at`, `updated_at`, `last_updated_at`).
- **Monetary Values (`PROPOSED`):** Integer **paise** (`INTEGER`, `currency CHAR(3) DEFAULT 'INR'`) — never `FLOAT`/`DOUBLE`. UI divides by `100` for `₹` display.
- **Nullable Accessibility Booleans (`CONFIRMED`):** `BOOLEAN NULL` where `true` = confirmed accessible, `false` = confirmed inaccessible, **`NULL` = unverified / `unavailable`**.

---

## 2. Enumerated Types (`PROPOSED`)

| Enum Name | Values | Matches Docs |
|---|---|---|
| `data_status_enum` | `verified`, `scheduled`, `estimated`, `community_reported`, `unavailable` | `02`, `03`, `04`, `07` |
| `transport_mode_enum` | `walk`, `city_bus`, `regional_bus`, `rail`, `auto_rickshaw`, `shared_auto`, `cycling` | `02`, `07` |
| `user_role_enum` | `commuter`, `moderator`, `admin` *(unauthenticated users are `anonymous` at runtime, not stored rows)* | `02`, `07`, `08` |
| `source_type_enum` | `official_agency`, `open_data_osm`, `field_survey`, `heuristic_model`, `community`, `demo_fixture` | `03` |
| `fare_rule_type_enum` | `flat`, `distance_band`, `base_plus_per_km`, `free` | `05` |
| `report_category_enum` | `delay`, `disruption`, `accessibility_barrier`, `fare_mismatch`, `missing_stop`, `safety_note`, `other` | `02`, `07` |
| `report_severity_enum` | `low`, `medium`, `high` | `05`, `07` |
| `report_status_enum` | `pending_review`, `published_unverified`, `verified`, `resolved`, `rejected`, `expired` | `02`, `07` |

---

## 3. Entity-Relationship Diagram

```mermaid
erDiagram
    DATA_SOURCES ||--o{ STOPS : documents
    DATA_SOURCES ||--o{ ROUTES : documents
    DATA_SOURCES ||--o{ FARE_RULES : documents
    DATA_SOURCES ||--o{ TRANSIT_UPDATES : documents

    ROUTES ||--o{ ROUTE_STOPS : contains
    STOPS ||--o{ ROUTE_STOPS : appears_in
    ROUTES ||--o{ ROUTE_SCHEDULES : has
    ROUTES ||--o{ FARE_RULES : priced_by

    STOPS ||--o{ STOP_TRANSFERS : from_stop
    STOPS ||--o{ STOP_TRANSFERS : to_stop

    USERS ||--o| USER_PREFERENCES : configures
    USERS ||--o{ COMMUNITY_REPORTS : submits
    USERS ||--o{ COMMUNITY_REPORTS : reviews
    USERS ||--o{ AUDIT_LOGS : performs
    USERS ||--o{ SAVED_PLACES : saves

    STOPS ||--o{ COMMUNITY_REPORTS : affects
    ROUTES ||--o{ COMMUNITY_REPORTS : affects
    STOPS ||--o{ TRANSIT_UPDATES : affects
    ROUTES ||--o{ TRANSIT_UPDATES : affects

    DATA_SOURCES {
        uuid id PK
        text name
        enum source_type
        text url
        text license
        enum default_status
        boolean is_demo_fixture
        timestamptz collected_at
    }

    STOPS {
        uuid id PK
        text external_code
        text name
        text locality
        geometry location
        jsonb supported_modes
        boolean wheelchair_accessible
        boolean step_free_access
        boolean has_seating
        boolean tactile_paving
        enum accessibility_status
        uuid source_id FK
        enum data_status
        timestamptz last_updated_at
    }

    ROUTES {
        uuid id PK
        text route_code
        text name
        enum mode
        geometry path_geom
        boolean wheelchair_accessible
        boolean seating_priority_info
        boolean is_active
        uuid source_id FK
        enum data_status
        timestamptz last_updated_at
    }

    ROUTE_STOPS {
        uuid id PK
        uuid route_id FK
        uuid stop_id FK
        int stop_sequence
        int distance_from_start_m
        int avg_segment_duration_sec
        enum data_status
    }

    ROUTE_SCHEDULES {
        uuid id PK
        uuid route_id FK
        int day_mask
        time start_time_local
        time end_time_local
        int headway_min_sec
        int headway_max_sec
        uuid source_id FK
        enum data_status
    }

    FARE_RULES {
        uuid id PK
        enum mode
        uuid route_id FK
        enum rule_type
        int base_min_paise
        int base_max_paise
        int per_km_min_paise
        int per_km_max_paise
        jsonb bands_json
        char currency
        uuid source_id FK
        enum data_status
        date effective_from
        date effective_to
    }

    STOP_TRANSFERS {
        uuid id PK
        uuid from_stop_id FK
        uuid to_stop_id FK
        int walk_distance_m
        int walk_duration_sec
        boolean step_free
        enum data_status
        uuid source_id FK
    }

    USERS {
        uuid id PK
        text email UK
        text password_hash
        text display_name
        enum role
        boolean is_active
        timestamptz created_at
    }

    USER_PREFERENCES {
        uuid user_id PK
        text language
        boolean wheelchair_accessible
        boolean step_free_preferred
        boolean reduced_walking
        int max_walk_distance_m
        boolean low_vision_high_contrast
        boolean screen_reader_friendly
        boolean audio_guidance_preferred
        boolean seating_priority_needed
        boolean fewer_transfers
    }

    COMMUNITY_REPORTS {
        uuid id PK
        uuid reporter_id FK
        enum category
        enum severity
        text description
        geometry location
        uuid stop_id FK
        uuid route_id FK
        text attachment_key
        jsonb ai_classification_json
        enum status
        enum data_status
        uuid reviewed_by FK
        timestamptz reviewed_at
        timestamptz expires_at
        timestamptz created_at
    }

    TRANSIT_UPDATES {
        uuid id PK
        text title
        text body
        enum severity
        uuid stop_id FK
        uuid route_id FK
        uuid source_id FK
        enum data_status
        timestamptz valid_from
        timestamptz valid_until
    }

    JOURNEY_SEARCH_LOGS {
        uuid id PK
        text origin_cell
        text destination_cell
        text optimization_mode
        jsonb accessibility_flags_used
        int options_returned
        boolean used_ai_assistant
        timestamptz created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid actor_id FK
        text action
        text entity_type
        uuid entity_id
        jsonb metadata_json
        timestamptz created_at
    }
```

---

## 4. Table Definitions & Key Constraints

### 4.1 Provenance & Core Transit Tables

| Table | Key Constraints & Indexes | Notes |
|---|---|---|
| `data_sources` | `CHECK (name <> '')`; unique `(name, collected_at)` | Central registry required by [03-data-strategy.md](03-data-strategy.md) |
| `stops` | `GIST(location)`, `GIN(name gin_trgm_ops)` (if `pg_trgm` enabled), `INDEX(data_status)`, `INDEX(is_active)` | Includes `name_localized JSONB` (`PROPOSED`) for Marathi/Hindi labels; `wheelchair_accessible`, `step_free_access`, `has_seating`, `tactile_paving` default to `NULL` |
| `routes` | `GIST(path_geom)`, `INDEX(mode, is_active)`, `UNIQUE(route_code, source_id)` (partial where `route_code IS NOT NULL`) | Supports multi-direction variants via `direction_label` (`inbound` / `outbound` / `loop`) |
| `route_stops` | `UNIQUE(route_id, stop_sequence)`, `CHECK (stop_sequence >= 1)`, `CHECK (distance_from_start_m >= 0)`, `INDEX(stop_id)` | Ordered stops powering NetworkX graph edges and Explorer views |
| `route_schedules` | `CHECK (headway_max_sec >= headway_min_sec)`, `CHECK (end_time_local >= start_time_local)` | **Optional** — omitted rows explicitly mean `Schedule unavailable` |
| `fare_rules` | `CHECK (base_min_paise >= 0 AND base_max_paise >= base_min_paise)`, `CHECK (per_km_min_paise >= 0 AND per_km_max_paise >= per_km_min_paise)`, `CHECK (effective_to IS NULL OR effective_to >= effective_from)` | `route_id` nullable so mode-wide rules (e.g., `auto_rickshaw` tariff) work cleanly |
| `stop_transfers` | `CHECK (from_stop_id <> to_stop_id)`, `CHECK (walk_distance_m >= 0)`, `UNIQUE(from_stop_id, to_stop_id)` | Precomputed or curated walkable transfer links between stops |

### 4.2 Users, Personalization & Security Tables

| Table | Key Constraints & Indexes | Notes |
|---|---|---|
| `users` | `UNIQUE(lower(email))`, `CHECK (password_hash <> '')` | Stores Argon2id/bcrypt hash only; never plaintext passwords |
| `user_preferences` | `PK(user_id)` FK `ON DELETE CASCADE`, `CHECK (max_walk_distance_m IS NULL OR max_walk_distance_m BETWEEN 100 AND 5000)` | Canonical accessibility fields from [02-requirements.md](02-requirements.md) |
| `saved_places` | `INDEX(user_id)`, FK `ON DELETE CASCADE` | Optional user-saved favorite origins/destinations (`PROPOSED`, P2) |

### 4.3 Updates, Reports & Observability Tables

| Table | Key Constraints & Indexes | Notes |
|---|---|---|
| `community_reports` | `GIST(location)`, `INDEX(status, created_at DESC)`, `INDEX(expires_at)`, `CHECK (char_length(description) BETWEEN 10 AND 1500)` | `ai_classification_json` stores advisory Gemini triage separately from `status`/`data_status` |
| `transit_updates` | `INDEX(valid_until)`, `INDEX(route_id)`, `INDEX(stop_id)` | Official/verified advisories created by admins/moderators |
| `journey_search_logs` | `INDEX(created_at DESC)`, **no `user_id` or raw lat/lon** | Uses coarse grid cells (`origin_cell`, `destination_cell`) for privacy-preserving aggregate analytics |
| `audit_logs` | `INDEX(entity_type, entity_id)`, `INDEX(created_at DESC)` | Append-only governance log for role changes, dataset edits, report moderation, and graph rebuilds |

---

## 5. Data Privacy & Deletion Rules

- **No raw GPS trail tracking:** `journey_search_logs` stores coarse spatial cell keys (e.g., geohash precision 6 / ~1 km grid) and aggregate flags—not exact user coordinates, IP addresses, or `user_id`.
- **Account deletion (`PROPOSED`):** Hard-delete `user_preferences` and `saved_places`; anonymize `community_reports.reporter_id` (`ON DELETE SET NULL`) so valid transit barrier history stays intact without retaining personal identity.
- **Upload references:** `attachment_key` stores an opaque random UUID storage key (never original user filenames or filesystem paths).

---

## 6. Performance & Indexing Strategy

1. Spatial lookup (snapping lat/lon to stops): `GIST` index on `stops.location` with `ST_DWithin(location::geography, ..., radius_m)`.
2. Stop autocomplete: `pg_trgm` GIN index on `lower(name)` and `lower(locality)` (fallback `ILIKE` prefix if extension restricted).
3. Graph build query: Single indexed read across active `routes`, `route_stops`, `stops`, `stop_transfers`, and `fare_rules` — target `< 250 ms` for city-scale data.
4. Active updates/reports filter: Composite index on `(status, expires_at)` and `(valid_until)` to keep public feed queries fast.

---

## 7. Migration & Versioning Policy (`PROPOSED`)

- Every schema change goes through a reviewed Alembic migration in `backend/migrations/versions/`.
- Never alter committed migrations after they merge into `main`; write a new migration instead.
- Seed scripts (`data/seeds/`) must be **idempotent** (safe to re-run without duplicating stops or routes).
- Gate illustrative demo fixtures behind `ENABLE_DEMO_FIXTURES=true` (see [03-data-strategy.md](03-data-strategy.md)).

---

## 8. Open Decisions

| ID | Topic | Status |
|---|---|---|
| `OD-06` | Nullable `reporter_id` to allow anonymous community reports? | `OPEN DECISION` |
| `OD-16` | Enable PostgreSQL `pg_trgm` extension for fuzzy stop search (handles spelling variants like *Sambhajinagar* / landmark typos)? (`PROPOSED`: Yes) | `OPEN DECISION` |
| `OD-17` | Exact `journey_search_logs` retention window (e.g., 90 days vs. 1 year) | `OPEN DECISION` |
