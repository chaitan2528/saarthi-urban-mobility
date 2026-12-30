# 03 — Data Strategy & Reliability Framework

> **Document Status:** Baseline Blueprint (Phase 2 / Phase 5)  
> **Depends On:** [01-project-overview.md](01-project-overview.md), [02-requirements.md](02-requirements.md)  
> **Related Docs:** [06-database-schema.md](06-database-schema.md), [07-api-spec.md](07-api-spec.md), [05-architecture.md](05-architecture.md)

---

## 1. Purpose

Data integrity is the single most critical risk for SAARTHI. This document defines:

- The mandatory provenance and reliability taxonomy (`data_status`).
- How real, estimated, community-reported, and missing data are distinguished in the database, API, and UI.
- Known data-availability gaps for **Chhatrapati Sambhajinagar**.
- Rules forbidding fabricated real-time data or AI-invented transport facts.
- A safe onboarding pipeline for verified datasets and clearly labelled hackathon test fixtures.

---

## 2. Core Data Reliability Principles

1. **Zero fabrication:** Never invent real-world route numbers, official schedules, live vehicle positions, operator claims, or fare charts and present them as verified or real-time.
2. **Explicit provenance everywhere:** Every transit stop, route, schedule entry, fare rule, accessibility attribute, and update links to a `data_sources` record and exposes `data_status` + `last_updated_at`.
3. **Worst-case rollup for journeys:** If a planned journey combines two `verified` legs and one `estimated` leg, the journey summary displays `overall_data_status = "estimated"` (while keeping per-leg badges accurate).
4. **Honest absence:** Missing data is rendered as `unavailable` (e.g., *"Accessibility unverified"*, *"Schedule unavailable"*), never silently defaulted to `true`, `0`, or guessed values.
5. **No silent promotion:** Community reports and Gemini classifications cannot automatically promote data to `verified`; only authorized `moderator`/`admin` actions can do that with an audit record.

---

## 3. Canonical Reliability Classification (`data_status`)

| Enum Value | Definition | Permitted Examples | UI Treatment (`PROPOSED`) |
|---|---|---|---|
| `verified` | Confirmed against an authoritative operator/government publication or audited field survey with source citation and timestamp. | Official published stop coordinates, verified ramp access, official fare chart | Solid neutral/green badge: **Verified** + source date |
| `scheduled` | Derived from a published static timetable or official frequency window (not live GPS tracking). | Published departure times or static headway window | Blue/slate badge: **Scheduled (static)** + validity dates |
| `estimated` | Calculated heuristically via distance, speed assumptions, or routing models when official timing/fare data is missing. | Walk time at configured speed, distance-based auto fare band | Amber outline badge: **Estimated** + assumption note |
| `community_reported` | Submitted by commuters and not yet verified by an official source or administrator. | Crowdsourced delay report, broken ramp alert, stop remark | Orange/purple dashed badge: **Community Reported** + report time |
| `unavailable` | Required information is not currently present in the dataset or could not be verified. | Missing wheelchair status, missing timetable, no route data for corridor | Muted gray badge: **Unavailable** + neutral guidance |

### Overall Journey Rollup Precedence (`PROPOSED`)

Lowest-reliability precedence order (strictest wins when computing `overall_data_status`):

```text
unavailable > community_reported > estimated > scheduled > verified
```

> **Note:** For leg-level timing when only a static schedule or distance estimate exists, the UI must never use wording like *"Live"*, *"Arriving in X min (real-time)"*, or *"GPS tracked"*.

---

## 4. Chhatrapati Sambhajinagar Data Landscape & Gap Audit

No local transit datasets are currently present in this repository. Before Phase 6/9 implementation, the team must complete the source audit below and record actual confirmed sources:

| Data Category | Mode(s) | Current Repo Status | Expected Challenges | Verification Action Required |
|---|---|---|---|---|
| Road & footpath network | `walk`, `cycling`, road legs | `unavailable` (external OSM tiles/extracts planned) | Footpath completeness and sidewalk accessibility tags vary in OSM | Audit OpenStreetMap extract bounding box for Chhatrapati Sambhajinagar; check ODbL attribution requirements |
| City bus stops & route geometries | `city_bus` | `unavailable` | Open machine-readable GTFS feeds are typically absent or incomplete for many mid-sized Indian cities | Check official municipal/smart-city/transport authority portals and permissions |
| City bus schedules & frequencies | `city_bus` | `unavailable` | Printed/static timetables may change frequently and differ from actual operations | Collect official published timetables or mark as `unavailable` / `estimated` |
| City bus fare tables | `city_bus` | `unavailable` | Slab-based or stage-based fares require exact stage boundaries | Confirm official fare notifications; store source URL and effective date |
| Regional / intercity bus hubs & corridors | `regional_bus` | `unavailable` | Distinct from local intra-city routes; terminus locations must be verified | Verify major bus stand coordinates and only include confirmed data |
| Railway station access & regional rail | `rail` | `unavailable` | Official rail timetables are external/restricted; avoid scraping without permission | Decide whether rail is modelled solely as a **major transfer hub** (stop node) or with static links |
| Auto-rickshaw / shared auto norms | `auto_rickshaw`, `shared_auto` | `unavailable` | Shared routes are often informal; metered vs. fixed-route fares vary | Check published Maharashtra/regional auto tariff notifications if citing metered bands; mark informal routes as `estimated` or `unavailable` |
| Stop & vehicle accessibility metadata | All modes | `unavailable` | Rarely available in open datasets (ramps, tactile paving, step height, low-floor buses) | Use `unavailable` by default; support verified admin updates and clearly tagged `community_reported` barriers |
| Live vehicle GPS / real-time disruptions | All modes | `unavailable` | No public real-time API confirmed | Explicitly out of scope for MVP unless an official feed is confirmed |

---

## 5. Handling Sample / Fixture Data for Hackathon Development

Because local transit feeds may not be fully available on day one, SAARTHI separates **automated test fixtures** and **demo datasets** from production data:

1. **Automated test fixtures (`backend/tests/fixtures/`):** Minimal synthetic graphs (e.g., 5–10 fictional stops named clearly like `Test Stop A`) used strictly by `pytest`. Never loaded into the live demo database.
2. **Demo seed data (`data/seeds/`):**
   - If using **verified real data**: include a `manifest.json` listing `source_name`, `source_url`, `license`, `collected_at`, `collected_by`, and `data_status`.
   - If any illustrative records are needed to demonstrate multimodal UI flows where official data is missing: **explicitly flag them** with `data_status = "estimated"` (or `is_demo_fixture = true` in `data_sources`), name the source `"SAARTHI Illustrative Prototype Data — Not Official"`, and surface a persistent non-dismissable banner in the UI whenever demo fixtures are active.
3. **Environment gate (`PROPOSED`):** Loading illustrative seed data requires an explicit env flag (`ENABLE_DEMO_FIXTURES=true`) and is disabled by default in production configuration.

---

## 6. Metadata & Provenance Contract

Every source registered in `data_sources` captures:

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Human-readable source label |
| `source_type` | Yes | `official_agency`, `open_data_osm`, `field_survey`, `heuristic_model`, `community`, `demo_fixture` |
| `url` | No | Public URL or reference document path |
| `license` | Yes | License / usage permission (e.g., `ODbL-1.0` for OSM, `Internal Audit`, `Pending Confirmation`) |
| `default_status` | Yes | One of the five `data_status` values |
| `is_demo_fixture` | Yes | Boolean flag distinguishing illustrative records |
| `effective_from` / `effective_to` | No | Validity window for schedules/fare charts |
| `collected_at` | Yes | UTC timestamp when dataset was captured |
| `notes` | No | Known caveats, missing fields, or geographic limitations |

---

## 7. Data Ingestion & Quality Workflow (`PROPOSED`)

```mermaid
flowchart LR
    RAW[Raw File / Source<br/>CSV, GeoJSON, GTFS] --> MAN[Provenance Manifest<br/>License & Status Check]
    MAN --> VAL[Schema & CRS Validation<br/>EPSG:4326, Bounds Check]
    VAL -->|Errors| REJ[Quarantine & Error Report]
    VAL -->|Valid| STAGE[Staging Load]
    STAGE --> QA[Data Quality Checks<br/>Dupes, Orphans, Fare Sanity]
    QA -->|Approved by Admin| DB[(PostgreSQL + PostGIS)]
    DB --> GRAPH[Rebuild NetworkX Graph]
```

Key validation checks before any dataset enters PostgreSQL:
- Coordinate bounding-box sanity check covering Chhatrapati Sambhajinagar region (rejects swapped lat/lon or `(0, 0)` null islands).
- Required `source_id`, `data_status`, and `last_updated_at` present on every record.
- No negative durations, negative distances, or negative fare values; `fare_max_paise >= fare_min_paise`.
- Stop references on routes and edges resolve cleanly (no orphan foreign keys).
- Duplicate stop detection within configurable radius (e.g., `15 m`) flagged for manual review.
- Accessibility booleans allow `NULL` (mapped to `unavailable`), **never** auto-filled to `true`.

---

## 8. Licensing & Attribution Requirements

- **OpenStreetMap:** Must display visible attribution (`© OpenStreetMap contributors`) on Leaflet maps and document ODbL obligations if distributing modified OSM extracts.
- **Public tile servers:** Avoid heavy automated tile scraping or high-volume demo caching against OSM's community tile servers; document tile provider usage limits and allow configuring `VITE_MAP_TILE_URL` for alternative compliant providers.
- **Third-party transit data:** Do not ingest proprietary APIs, copyrighted PDFs, or scraped websites unless license/permission is verified and logged in `data_sources`.
- **Community uploads:** Define clear retention rules and avoid collecting identifying metadata (EXIF GPS stripping is recommended in [08-security-and-privacy.md](08-security-and-privacy.md)).

---

## 9. Freshness & Staleness Rules (`PROPOSED`)

| Data Type | Recommended Freshness Threshold | Behavior When Stale |
|---|---|---|
| Verified fare tables | Review every 6 months or upon tariff notice | Flag UI notice: *"Verify latest fare on board"* |
| Static schedules | Review every 3 months or upon timetable change | Append staleness warning badge |
| Community disruption reports | Auto-expire display priority after 6–24 h (category-dependent) unless refreshed/verified | Move from *Active* to *Historical / Expired* |
| Accessibility barrier reports | Remain visible until marked resolved or rejected | Show *"Reported X days ago — unverified"* |

---

## 10. Open Decisions

| ID | Question | Impact | Status |
|---|---|---|---|
| `OD-02` | Which real Chhatrapati Sambhajinagar transit sources are available to the team before coding? | Determines Phase 6/9 seed format (GTFS vs. CSV/GeoJSON) | `OPEN DECISION` |
| `OD-10` | Should `rail` be modelled as transfer hub stop(s) only or with station-to-station links? | Affects routing graph schema and edge types | `OPEN DECISION` |
| `OD-11` | Which fare calculation basis applies for `auto_rickshaw` / `shared_auto` if official tariffs are confirmed? | Determines `fare_rules` seed parameters | `OPEN DECISION` |
| `OD-12` | Acceptable fallback tile provider if public OSM tiles throttle during hackathon demo | Avoids broken map tiles during presentation | `OPEN DECISION` |
