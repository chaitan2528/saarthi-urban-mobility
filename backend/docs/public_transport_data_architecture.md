# Public Transport Data Architecture & Data Audit (`Phase 6.1`)

> **Status:** Schema & Provenance Foundation (No transit routes or fares imported yet)  
> **Migration:** `0004_public_transport_arch` (`backend/alembic/versions/0004_public_transport_data_architecture.py`)  
> **Database:** PostgreSQL 17 (SQLAlchemy 2.x + Alembic)

---

## 1. Purpose

This document defines SAARTHI's relational public transport data architecture before any official or open transit datasets for Chhatrapati Sambhajinagar are ingested. It guarantees that **every stop, route, schedule, and fare retains explicit source provenance and verification status**, and that missing data stays `NULL` rather than being guessed or fabricated.

---

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    TRANSPORT_DATA_SOURCES ||--o{ TRANSIT_STOPS : documents
    TRANSPORT_DATA_SOURCES ||--o{ TRANSIT_ROUTES : documents
    TRANSPORT_DATA_SOURCES ||--o{ TRANSIT_SCHEDULES : documents
    TRANSPORT_DATA_SOURCES ||--o{ TRANSIT_FARES : documents

    TRANSPORT_AGENCIES ||--o{ TRANSIT_ROUTES : operates
    TRANSPORT_AGENCIES ||--o{ TRANSIT_FARES : publishes

    TRANSIT_ROUTES ||--o{ TRANSIT_ROUTE_STOPS : ordered_by
    TRANSIT_STOPS ||--o{ TRANSIT_ROUTE_STOPS : appears_in
    TRANSIT_ROUTES ||--o{ TRANSIT_SCHEDULES : scheduled_by
    TRANSIT_ROUTES ||--o{ TRANSIT_FARES : priced_for

    TRANSIT_STOPS ||--o{ TRANSIT_ROUTES : origin_of
    TRANSIT_STOPS ||--o{ TRANSIT_ROUTES : destination_of
```

---

## 3. Database Design Summary

| Table | Role | Key Constraints & Indexes |
|---|---|---|
| `transport_data_sources` | Central provenance registry (`source_name`, `source_url`, `source_type`, `retrieved_at`, `published_at`, `verification_status`, `notes`) | `CHECK (verification_status IN ...)`, indexed on `source_name`, `verification_status` |
| `transport_agencies` | Transit operators (`name`, `agency_type`, `contact_information`, `website`, `created_at`) | `UNIQUE (name)` |
| `transit_stops` | Physical stop/station nodes (`external_id`, `name`, nullable `latitude`/`longitude`, `locality`, `landmark`, `wheelchair_boarding_status`, `data_status`, `source_id`, `last_verified_at`) | Lat `[-90, 90]`, Lon `[-180, 180]`, paired `(latitude IS NULL) = (longitude IS NULL)`, `wheelchair_boarding_status IN ('accessible', 'inaccessible', 'unknown')`, FK `RESTRICT` to `transport_data_sources` |
| `transit_routes` | Operator routes (`external_id`, `agency_id`, `route_number`, `route_name`, `transport_mode`, `direction`, nullable `origin_stop_id`/`destination_stop_id`, `data_status`, `source_id`, `last_verified_at`) | `UNIQUE (agency_id, external_id)`, FK `RESTRICT` to agency/source, `SET NULL` on optional endpoint stops |
| `transit_route_stops` | Ordered stop sequences (`route_id`, `stop_id`, `stop_sequence`, nullable `estimated_distance_from_previous`) | `UNIQUE (route_id, stop_sequence)`, `CHECK (stop_sequence >= 1)`, `CHECK (estimated_distance_from_previous >= 0)` |
| `transit_schedules` | Static timetable/headway records (`route_id`, `direction`, nullable `first_departure`/`last_departure`/`frequency_minutes`/`operating_days`, `effective_from`/`effective_until`, `data_status`, `source_id`, `last_verified_at`) | `CHECK (frequency_minutes > 0)` |
| `transit_fares` | INR fare rules (`agency_id`, nullable `route_id`, `fare_type`, `minimum_distance`/`maximum_distance`, `Numeric(10, 2)` nullable `adult_fare`/`child_fare`, `concession_type`, `effective_from`/`effective_until`, `data_status`, `source_id`, `last_verified_at`) | Non-negative distance & fare `CHECK`s; `route_id` nullable for agency-wide distance-band tariffs |

---

## 4. Data Provenance & Verification Rules

### Canonical Statuses
All transit entities (`stops`, `routes`, `schedules`, `fares`, and `transport_data_sources.verification_status`) use one of five enforced statuses:

- `verified` — Confirmed against an authoritative agency publication or audited field survey.
- `unverified` — Imported from an external or secondary source awaiting official confirmation.
- `estimated` — Derived heuristically (e.g., inter-stop distance estimate) and never presented as official.
- `outdated` — Previously valid data whose effective window has expired or is known to be stale.
- `unavailable` — Explicitly marks missing timetable/fare/accessibility coverage.

### Non-Negotiable Data Quality Rules
1. **No synthetic inference:** Never infer missing stop coordinates from route endpoints, and never guess intermediate stop sequences.
2. **Preserve `NULL` for missing values:** Missing `latitude`/`longitude`, `first_departure`/`last_departure`/`frequency_minutes`, and `adult_fare`/`child_fare` must remain `NULL`.
3. **Mandatory source linkage:** Every `transit_stops`, `transit_routes`, `transit_schedules`, and `transit_fares` row requires a valid `source_id` (`ON DELETE RESTRICT`).
4. **No silent promotion:** Importing data must never default `data_status` to `verified` without explicit verification metadata (`last_verified_at` and source audit).

---

## 5. Import Strategy (`Upcoming Phase 6.2+`)

1. Register the dataset in `transport_data_sources` with `source_url`, `retrieved_at`, and honest `verification_status`.
2. Validate CSV/JSON/GTFS rows through Pydantic schemas (`TransitStopCreate`, `TransitRouteCreate`, `TransitRouteStopCreate`, `TransitScheduleCreate`, `TransitFareCreate`) before database insertion.
3. Reject out-of-range coordinates, half-populated `(lat, lon)` pairs, negative distances/fares, and duplicate `(route_id, stop_sequence)` entries.
4. Load inside an explicit database transaction so partial failures roll back cleanly.

---

## 6. Future Integration with the Journey Planner

Once verified datasets are onboarded:
- `TransitRoute` + `TransitRouteStop` will populate a multimodal transit graph alongside existing OSRM road estimates.
- `TransitFare` (`Numeric(10, 2)`) will replace `estimated_cost: null` only for routes/agencies with active fare rules.
- `TransitStop.wheelchair_boarding_status` will feed into `accessibility_service` while preserving tri-state honesty (`accessible`, `inaccessible`, `unknown`).
