# SAARTHI Public Transport Data Ingestion & Validation (Phase 6.3)

## Overview

Phase 6.3 provides safe, provenance-preserving CSV validation and transactional import tooling for the seven public transport tables introduced in Phase 6.1 (`transport_data_sources`, `transport_agencies`, `transit_stops`, `transit_routes`, `transit_route_stops`, `transit_schedules`, `transit_fares`).

No verified Chhatrapati Sambhajinagar transit dataset is bundled. The ingestion pipeline is designed so authentic datasets can be dry-run validated first and imported safely without fabricating schedules, coordinates, fares, or accessibility claims.

---

## Supported CSV Datasets & Formats

Templates live under `backend/data/transport/templates/`:

| `dataset_type` | Template File | Required Columns (Non-Empty) | Key Optional / Nullable Columns |
| :--- | :--- | :--- | :--- |
| `agencies` | `agencies_template.csv` | `name`, `agency_type` | `contact_information`, `website` |
| `stops` | `stops_template.csv` | `name`, `source_name` (or `default_source_id`) | `external_id`, `latitude`, `longitude`, `locality`, `landmark`, `wheelchair_boarding_status` (`unknown` default), `data_status` (`unverified` default), `last_verified_at` |
| `routes` | `routes_template.csv` | `agency_name`, `route_name`, `transport_mode`, `source_name` (or `default_source_id`) | `external_id`, `route_number`, `direction`, `origin_stop_external_id`, `destination_stop_external_id`, `data_status`, `last_verified_at` |
| `route_stops` | `route_stops_template.csv` | `route_external_id`, `stop_external_id`, `stop_sequence` | `estimated_distance_from_previous` |
| `schedules` | `schedules_template.csv` | `route_external_id`, `source_name` (or `default_source_id`) | `direction`, `first_departure`, `last_departure`, `frequency_minutes`, `operating_days`, `effective_from`, `effective_until`, `data_status`, `last_verified_at` |
| `fares` | `fares_template.csv` | `agency_name`, `fare_type`, `source_name` (or `default_source_id`) | `route_external_id`, `minimum_distance`, `maximum_distance`, `adult_fare`, `child_fare`, `concession_type`, `effective_from`, `effective_until`, `data_status`, `last_verified_at` |

### General CSV Rules
- File extension must be `.csv`; encoding must be UTF-8 (BOM supported).
- Upload size is bounded by `MAX_UPLOAD_SIZE_BYTES` (default 5 MB).
- All expected template headers must be present; missing required columns fail validation immediately.
- Empty cells remain `NULL` in PostgreSQL—missing coordinates, fares, or departure times are never inferred or filled in.

---

## Validation Rules

1. **UUID & Reference Checks:**
   - `default_source_id` (if supplied) must match an existing `TransportDataSource.id`.
   - `source_name` (if supplied) must resolve to an existing `TransportDataSource.source_name`.
   - Foreign keys (`agency_name`, `origin_stop_external_id`, `destination_stop_external_id`, `route_external_id`, `stop_external_id`) must resolve to existing database records.
2. **Coordinates (`stops`):**
   - `latitude` must be in `[-90.0, 90.0]`; `longitude` must be in `[-180.0, 180.0]`.
   - Both `latitude` and `longitude` must be provided together, or both omitted (`NULL`).
3. **Modes & Statuses:**
   - `transport_mode`: `city_bus`, `regional_bus`, `rail`, `auto_rickshaw`, `shared_auto`, `other`.
   - `wheelchair_boarding_status`: `accessible`, `inaccessible`, `unknown` (default `unknown`).
   - `data_status`: `verified`, `unverified`, `estimated`, `outdated`, `unavailable`.
4. **Route-Stop Sequences (`route_stops`):**
   - `stop_sequence` must be an integer `>= 1`.
   - Duplicate `(route_id, stop_sequence)` pairs within the CSV or already in PostgreSQL are flagged/rejected.
   - `estimated_distance_from_previous` must be `>= 0` when present.
5. **Schedules (`schedules`):**
   - `first_departure` and `last_departure` use ISO `HH:MM` or `HH:MM:SS`.
   - `frequency_minutes` must be `> 0`.
   - `effective_from <= effective_until` when both dates (`YYYY-MM-DD`) are provided.
   - `last_departure` cannot be earlier than `first_departure`.
6. **Fares (`fares`):**
   - `adult_fare` and `child_fare` must be `>= 0`.
   - `minimum_distance` and `maximum_distance` must be `>= 0`, with `minimum_distance <= maximum_distance`.
   - `effective_from <= effective_until` when both dates are provided.

---

## Provenance Requirements

- Every `stops`, `routes`, `schedules`, and `fares` record **must** reference an existing `TransportDataSource` (either via the CSV `source_name` column or the `default_source_id` form field).
- Importing from an official source does **not** automatically set `data_status = "verified"`. The caller/CSV must explicitly supply `data_status` (defaulting to `"unverified"` for stops/routes and `"unavailable"` for schedules/fares) and `last_verified_at` when verified.
- `external_id` values are preserved for traceability and duplicate detection.

---

## Dry-Run vs. Safe Import Workflow

1. **Dry-Run Validation (`POST /api/v1/admin/transport/validate`):**
   - Parses and validates the CSV against Pydantic/domain rules and current PostgreSQL foreign keys and uniqueness constraints.
   - Produces a structured `TransitImportReport` with `total_records`, `valid_records`, `invalid_records`, `warnings`, `duplicate_candidates`, `errors`, and `import_status` (`dry_run_passed` or `dry_run_failed`).
   - **Never modifies PostgreSQL.**

2. **Safe Transactional Import (`POST /api/v1/admin/transport/import`):**
   - Runs the same validation first.
   - If any validation `errors` exist, aborts without writing (`import_status = "failed_rolled_back"`).
   - Skips exact duplicate candidates safely without overwriting existing PostgreSQL rows (`skipped_records`).
   - Inserts validated new records inside a single SQLAlchemy transaction; any `SQLAlchemyError` triggers `db.rollback()` and returns `import_status = "failed_rolled_back"`.

3. **Status Inspection (`GET /api/v1/admin/transport/imports/status`):**
   - Returns live PostgreSQL row counts across all 7 public transport tables and the most recent process-local import/validation reports (up to 20). Note: `_RECENT_REPORTS` is in-memory and process-local.

---

## Security Considerations

- All `/api/v1/admin/transport/*` endpoints require the `X-Admin-Token` header, verified via constant-time `secrets.compare_digest` against `ADMIN_API_TOKEN`.
- If `ADMIN_API_TOKEN` is unset, endpoints fail closed with `HTTP 403`. Invalid/missing tokens return `HTTP 401`.
- **Production Requirement:** `X-Admin-Token` is an interim development-phase mechanism. Before production deployment, replace it with full administrator authentication and role-based access control (RBAC) with audit logging.

---

## Example Commands

```bash
# 1. Dry-run validate a stops CSV
curl -X POST "http://localhost:8000/api/v1/admin/transport/validate" \
  -H "X-Admin-Token: $ADMIN_API_TOKEN" \
  -F "dataset_type=stops" \
  -F "file=@backend/data/transport/templates/stops_template.csv"

# 2. Import a validated agencies CSV
curl -X POST "http://localhost:8000/api/v1/admin/transport/import" \
  -H "X-Admin-Token: $ADMIN_API_TOKEN" \
  -F "dataset_type=agencies" \
  -F "file=@agencies.csv"

# 3. Check transport table counts and recent reports
curl -X GET "http://localhost:8000/api/v1/admin/transport/imports/status" \
  -H "X-Admin-Token: $ADMIN_API_TOKEN"
```
