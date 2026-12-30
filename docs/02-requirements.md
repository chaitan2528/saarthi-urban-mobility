# 02 — Requirements Analysis

> **Document Status:** Baseline Blueprint (Phase 2)  
> **Depends On:** [01-project-overview.md](01-project-overview.md)  
> **Related Docs:** [03-data-strategy.md](03-data-strategy.md), [04-ui-ux-wireframes.md](04-ui-ux-wireframes.md), [07-api-spec.md](07-api-spec.md), [09-testing-strategy.md](09-testing-strategy.md)

---

## 1. Purpose

This document defines the user personas, functional requirements (`FR`), non-functional requirements (`NFR`), accessibility requirements (`ACC`), AI guardrail requirements (`AI`), and explicit assumptions for SAARTHI. Every requirement is tagged with its priority (`P0`, `P1`, `P2`) and decision status (`CONFIRMED`, `PROPOSED`, `OPEN DECISION`).

---

## 2. User Personas & Roles

### 2.1 System Roles (`user_role` enum)

| Role | Authentication | Description | Status |
|---|---|---|---|
| `anonymous` | Not required | Public commuter: search stops, plan/compare journeys, view explorer, read public updates, use rate-limited AI assistant | `CONFIRMED` |
| `commuter` | Required (JWT / session) | Registered commuter: save accessibility preferences & favorite routes, submit community reports, view own submissions | `PROPOSED` |
| `moderator` | Required | Reviews, verifies, flags, or rejects community reports | `PROPOSED` |
| `admin` | Required | Full access: manage transport datasets/provenance, manage users/roles, moderate reports, view analytics | `CONFIRMED` |

### 2.2 Target Commuter Personas

1. **Daily Student / Office Commuter:** Wants fast, low-cost multimodal options with clear transfer points and total fare range.
2. **Wheelchair User / Mobility-Aid Rider:** Requires step-free stops, wheelchair-accessible vehicles where known, minimal transfers, and honest flags whenever accessibility status is `unavailable`.
3. **Elderly / Reduced-Walking Commuter:** Needs short walking legs (`max_walk_distance_m`), seating priority awareness, and straightforward transfer instructions.
4. **Low-Vision / Screen-Reader User:** Needs high-contrast UI, semantic headings, keyboard-only navigation, and complete text-based itineraries independent of the Leaflet map.
5. **First-Time Visitor / Regional-Language Rider:** Needs landmark-based origin/destination lookup and plain-language (multilingual) journey explanations.
6. **Transport Administrator / Data Steward:** Needs tools to inspect data freshness, publish verified updates, moderate community reports, and see aggregate demand gaps without accessing personal commuter trails.

---

## 3. Shared Domain Vocabulary

These canonical values are shared across all SAARTHI layers (UI, API, database, and AI schemas):

### 3.1 Data Reliability (`data_status`)

`verified` · `scheduled` · `estimated` · `community_reported` · `unavailable`

*(Defined in detail in [03-data-strategy.md](03-data-strategy.md).)*

### 3.2 Transport Modes (`transport_mode`)

`walk` · `city_bus` · `regional_bus` · `rail` · `auto_rickshaw` · `shared_auto` · `cycling`

*(A mode is routable only when backed by active graph edges/rules in the database; `cycling` is optional post-MVP unless local data supports it.)*

### 3.3 Accessibility Preferences

| Field | Type | Meaning |
|---|---|---|
| `wheelchair_accessible` | `boolean` | Prefer/require stops and modes marked wheelchair accessible |
| `step_free_preferred` | `boolean` | Penalize or avoid known steps/unverified curb access |
| `reduced_walking` | `boolean` | Minimize total walking distance and prioritize low-walk transfers |
| `max_walk_distance_m` | `integer \| null` | Maximum tolerable walk distance per leg or total (range e.g. `100–5000`) |
| `low_vision_high_contrast` | `boolean` | UI preference for high-contrast theme and larger typography |
| `screen_reader_friendly` | `boolean` | Ensure concise text-first itinerary output and ARIA announcements |
| `audio_guidance_preferred` | `boolean` | Preference flag for future audio cues (`PROPOSED` metadata only in MVP) |
| `seating_priority_needed` | `boolean` | Prefer modes/routes with noted seating availability where known |
| `fewer_transfers` | `boolean` | Strongly penalize transfer count during route ranking |

---

## 4. Functional Requirements

### 4.1 Core Journey Planning & Multimodal Routing (`P0`)

| ID | Requirement | Status | Acceptance Criteria |
|---|---|---|---|
| `FR-01` | Commuters can search stops/landmarks by text autocomplete or select coordinates on the map as origin and destination. | `CONFIRMED` | Returns matching stops with mode tags and locality; handles empty/no-match queries clearly. |
| `FR-02` | Commuters can plan journeys with optional departure time preference and optimization mode (`fastest`, `cheapest`, `fewest_transfers`, `most_accessible`, `balanced`). | `CONFIRMED` | Request validates inputs and calls deterministic backend routing service. |
| `FR-03` | The planner returns ranked multimodal journey options combining configured modes and walk connectors. | `CONFIRMED` | Each option contains ordered `legs`, transfer summary, total duration range, distance, fare range, and provenance. |
| `FR-04` | If no viable route exists in available data, the system returns an explicit empty/unavailable state explaining why (e.g., outside coverage, accessibility constraint unsatisfied). | `CONFIRMED` | Never fabricates a synthetic route to fill empty results. |
| `FR-05` | Each journey leg displays its `data_status`, `source_name`, and `last_updated_at` timestamp (plus an explicit disclaimer if any leg is `estimated`, `community_reported`, or `unavailable`). | `CONFIRMED` | UI and API response expose leg-level provenance and overall journey lowest-confidence status. |
| `FR-06` | Commuters can compare at least 2–4 returned journey options side by side on time, fare range (`INR`), transfers, walking distance, accessibility match, and data reliability. | `CONFIRMED` | Comparison view updates dynamically and works on mobile and desktop viewports. |
| `FR-07` | Fare estimation computes ranges from database-stored fare rules (base + per-km or slab rules) and flags missing rules as `unavailable`. | `CONFIRMED` | Fares are never hardcoded inside frontend components or generated by Gemini. |
| `FR-08` | Interactive Leaflet + OpenStreetMap map displays stops, active route polylines color/dash-coded by mode, transfer points, and selected journey geometry. | `CONFIRMED` | Selecting a journey card highlights its route on the map and fits bounds; map always includes OSM attribution. |
| `FR-09` | Commuters can view full step-by-step text itineraries synchronized with the map view. | `CONFIRMED` | Every map route is equally understandable without visual map interaction. |

### 4.2 Inclusive & Accessibility-Aware Planning (`P0`)

| ID | Requirement | Status | Acceptance Criteria |
|---|---|---|---|
| `ACC-01` | Commuters can toggle accessibility filters directly inside the journey planner (`wheelchair_accessible`, `step_free_preferred`, `reduced_walking`, `max_walk_distance_m`, `fewer_transfers`, `seating_priority_needed`). | `CONFIRMED` | Filters are sent to backend and measurably adjust candidate scoring or exclusion. |
| `ACC-02` | The planner distinguishes between **confirmed inaccessible**, **confirmed accessible**, and **accessibility unknown (`unavailable`)** stops/modes. | `CONFIRMED` | Strict wheelchair mode excludes confirmed inaccessible segments and clearly warns on unknown segments rather than falsely claiming full accessibility. |
| `ACC-03` | UI complies with WCAG 2.1 Level AA targets: semantic HTML, ≥ 4.5:1 text contrast (≥ 3:1 large text/UI), visible focus rings, keyboard-only operation, and `aria-live` announcements for async route results. | `PROPOSED` | Passes automated axe/Lighthouse checks and manual keyboard walkthrough on core planner. |
| `ACC-04` | Registered commuters can save default accessibility preferences to their profile; anonymous users can persist them locally in browser storage (`localStorage`). | `PROPOSED` | Preference toggles survive page reload without requiring login. |
| `ACC-05` | High-contrast and text-scaling friendly layout supports up to `200%` browser zoom without horizontal clipping of core planner controls. | `PROPOSED` | Verified visually at `360px` mobile and `1280px` desktop widths. |

### 4.3 Gemini-Powered AI Mobility Assistant (`P1`)

| ID | Requirement | Status | Acceptance Criteria |
|---|---|---|---|
| `AI-01` | Commuters can submit natural-language journey requests (e.g., *"I need a low-cost step-free option to the railway station before 9 AM"*). | `CONFIRMED` | Backend sends sanitized query + stop catalog hints to Gemini; receives structured JSON intent. |
| `AI-02` | Structured intent returned by Gemini is validated with strict Pydantic schemas (known enums, bounded numeric values, allowlisted stop IDs/names) before routing executes. | `CONFIRMED` | Invalid JSON, unknown modes, or prompt-injection anomalies are rejected safely with a helpful fallback message. |
| `AI-03` | After backend routing produces deterministic journeys, Gemini may generate a plain-language explanation comparing those exact options. | `CONFIRMED` | Prompt constrains Gemini to cite only provided journey fields; UI continues showing authoritative structured cards alongside any AI text. |
| `AI-04` | Gemini supports multilingual interaction (target languages pending `OD-01`). | `OPEN DECISION` | Language tag passed to backend; fallback messages localized or clearly noted. |
| `AI-05` | Gemini assists backend triage by classifying submitted community reports into category, severity, and summary. | `CONFIRMED` | Classification is advisory (`community_reported` / `pending_review`) and never auto-publishes as `verified`. |
| `AI-06` | Gemini API key is stored exclusively on the backend and never exposed to client bundles, responses, or logs. | `CONFIRMED` | Verified via frontend build inspection and secret scanning. |
| `AI-07` | If Gemini is disabled, slow, rate-limited, or fails, core deterministic journey planning remains 100% functional. | `CONFIRMED` | Graceful fallback message returned within configured timeout (`PROPOSED`: `10s`). |

### 4.4 Public Transport Explorer (`P2`)

| ID | Requirement | Status | Acceptance Criteria |
|---|---|---|---|
| `FR-10` | Commuters can browse transport modes, routes, and stops, filter by mode/accessibility/data status, and view stop details with geometry on the map. | `CONFIRMED` | Paginated API endpoints with provenance badges on each route and stop. |
| `FR-11` | Each route detail view shows ordered stops, typical headway/schedule **only if `verified` or `scheduled`**, fare rule summary, and known limitations. | `CONFIRMED` | Missing schedules render as `Schedule unavailable` rather than blank or guessed times. |

### 4.5 Transport Updates & Community Reporting (`P2`)

| ID | Requirement | Status | Acceptance Criteria |
|---|---|---|---|
| `FR-12` | Public feed lists active transport updates, advisories, and approved community reports with category, affected stop/route, status, and timestamp. | `CONFIRMED` | Distinguishes official/verified updates from `community_reported` items visually and in API payloads. |
| `FR-13` | Authenticated commuters (or rate-limited guests if approved under `OD-06`) can submit reports (delay, disruption, accessibility barrier, fare mismatch, missing stop, safety note) with optional image attachment. | `CONFIRMED` | Server validates text length, coordinates, MIME type, magic bytes, and max file size (`PROPOSED`: `5 MB`). |
| `FR-14` | New community reports enter `pending_review` moderation state and are clearly marked `community_reported` if displayed before official verification. | `CONFIRMED` | Only `moderator`/`admin` can elevate a report to `verified`. |

### 4.6 Authentication, Admin Dashboard & Analytics (`P2`)

| ID | Requirement | Status | Acceptance Criteria |
|---|---|---|---|
| `FR-15` | Users can register, log in, log out, and inspect their profile using securely hashed passwords (Argon2id or bcrypt via `passlib`/`argon2-cffi`). | `CONFIRMED` | No plaintext passwords; rate-limited auth endpoints; generic invalid-credential messages. |
| `FR-16` | Moderators/admins can approve, mark resolved, dismiss, or verify community reports with audit trail (`reviewed_by`, `reviewed_at`). | `CONFIRMED` | Server-side RBAC denies non-privileged roles with `403 Forbidden`. |
| `FR-17` | Admins can manage transit stops, routes, fare rules, data sources, and provenance metadata (`data_status`, `last_updated_at`). | `PROPOSED` | Changes invalidate/rebuild the in-memory routing graph cleanly and record audit log entries. |
| `FR-18` | Admin analytics dashboard displays aggregate counts: journey search volume, top origin-destination corridors (aggregated, no PII), accessibility filter usage, data coverage gaps, and report counts by status. | `CONFIRMED` | Zero exposure of individual users' private movement histories or raw IP addresses in dashboard charts. |

---

## 5. Non-Functional Requirements

| ID | Category | Target (`PROPOSED`) | Rationale |
|---|---|---|---|
| `NFR-01` | Performance | Standard deterministic journey plan P95 `< 800 ms` (local city-scale graph); AI-assisted request P95 `< 6 s` (timeout `10 s`) | Keeps planner responsive during demos and mobile use |
| `NFR-02` | Availability / Resilience | Core planner works even when Gemini API or optional OSRM instance is unreachable | Avoids single points of failure |
| `NFR-03` | Reliability | All DB writes transactional; startup checks confirm DB connectivity and PostGIS availability | Prevents silent corruption |
| `NFR-04` | Security | Input validation, parameterized ORM queries, RBAC, rate limiting, CSRF/XSS protections, secure headers, upload validation | Detailed in [08-security-and-privacy.md](08-security-and-privacy.md) |
| `NFR-05` | Privacy | Collect minimal personal data; do not store precise GPS home/work histories unless user explicitly saves favorites | Protects commuter privacy |
| `NFR-06` | Maintainability | Typed Python (mypy/Ruff) and TypeScript (`strict: true`), modular folder boundaries, OpenAPI auto-docs | Supports multi-developer collaboration |
| `NFR-07` | Observability | Structured JSON logs with `request_id`, latency, and error codes—never secrets, tokens, or raw passwords | Enables debugging without data leaks |
| `NFR-08` | Responsiveness | Mobile-first layouts from `360px` width up to `1440px+` desktop | Primary commuter device is smartphone |
| `NFR-09` | Portability | Reproducible local setup via `.env.example` and optional Docker Compose | Reduces onboarding friction across Windows/macOS/Linux |
| `NFR-10` | Attribution | Display OpenStreetMap and data-source attributions accurately wherever map tiles or external datasets are rendered | Required for license compliance |

---

## 6. Assumptions & Constraints

1. **No guaranteed real-time feed:** Real-time bus GPS, live traffic congestion, or live auto-rickshaw availability are assumed **unavailable** unless officially supplied later.
2. **Dataset readiness:** Journey planning accuracy strictly depends on verified/curated data imported via the process in [03-data-strategy.md](03-data-strategy.md).
3. **Graph scale:** City-scale urban transit graphs for Chhatrapati Sambhajinagar are expected to be small enough (hundreds to low thousands of stops/edges) to fit comfortably in memory using NetworkX on a single backend instance.
4. **Network connectivity:** Commuters may access the web app over unstable mobile networks; payloads should stay compact and avoid heavy decorative assets.
5. **Hackathon prototype status:** SAARTHI is a production-minded prototype, not a certified safety-critical navigation system; UI must communicate that commuters should verify on-ground signage and conditions.

---

## 7. Open Decisions

| ID | Question | Options | Status |
|---|---|---|---|
| `OD-06` | Allow anonymous community reports? | Require login (stronger anti-spam) vs. allow rate-limited guest reports with stricter moderation | `OPEN DECISION` |
| `OD-07` | Auth mechanism for SPA | HttpOnly Secure SameSite cookies vs. short-lived JWT Bearer + refresh rotation | `OPEN DECISION` |
| `OD-08` | Guest saved preferences | `localStorage` only vs. optional anonymous session token | `OPEN DECISION` |
| `OD-09` | Exact P0 vs. P1 cutoff for demo day | Whether Explorer/Community/Admin use simplified read-only views if time is tight | `OPEN DECISION` |
