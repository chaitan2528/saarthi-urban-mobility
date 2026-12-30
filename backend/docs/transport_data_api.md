# SAARTHI Public Transport Data Management APIs (Phase 6.4)

## Overview

Phase 6.4 exposes:
1. **Read-only Public Transport APIs** (`/api/v1/transport/*`) for querying agencies, routes, stops, nearby stops, ordered route stops, schedules, and fares with explicit data provenance and verification transparency.
2. **Protected Administrative Management APIs** (`/api/v1/admin/transport/*`) for registering provenance sources, creating/updating agencies, stops, routes, route-stop sequences, schedules, and fares without silent overwrites.

---

## Data Quality & Provenance Transparency

Every public stop, route, schedule, and fare response embeds a `data_quality` object:

```json
{
  "data_status": "unverified",
  "is_verified": false,
  "is_estimated": false,
  "is_outdated": false,
  "is_unavailable": false,
  "last_verified_at": null,
  "source": {
    "id": "uuid",
    "source_name": "Source Name",
    "source_url": "https://...",
    "source_type": "official_website",
    "retrieved_at": "2026-12-30T00:00:00Z",
    "published_at": null,
    "verification_status": "unverified",
    "notes": null
  }
}
```

- `data_status` is one of `verified`, `unverified`, `estimated`, `outdated`, `unavailable`.
- Missing coordinates remain `null` (`has_coordinates: false`), missing departure times/frequencies remain `null`, and missing fare amounts remain `null`.
- Unavailable data is never presented as confirmed.

---

## Public Read-Only Endpoints (`/api/v1/transport`)

All public endpoints require no authentication and perform read-only queries with eager relationship loading (`joinedload`) and database pagination.

| Method & Path | Description | Key Query Parameters |
| :--- | :--- | :--- |
| `GET /api/v1/transport/agencies` | List agencies | `search`, `agency_type`, `limit` (1–100), `offset` (>=0) |
| `GET /api/v1/transport/routes` | Search/filter routes | `route_number`, `route_name`, `agency` (UUID or name substring), `transport_mode`, `data_status`, `limit`, `offset` |
| `GET /api/v1/transport/routes/{route_id}` | Single route detail + counts | Path `route_id` (UUID) |
| `GET /api/v1/transport/routes/{route_id}/stops` | Ordered stops on route | Path `route_id` (UUID) |
| `GET /api/v1/transport/routes/{route_id}/schedules` | Schedules for route | `data_status` |
| `GET /api/v1/transport/routes/{route_id}/fares` | Route-specific & agency-general fares | `fare_type`, `concession_type`, `data_status` |
| `GET /api/v1/transport/stops` | Search/filter stops | `name`, `locality`, `data_status`, `wheelchair_boarding_status`, `has_coordinates`, `limit`, `offset` |
| `GET /api/v1/transport/stops/nearby` | Geographic radius search | `latitude` (req), `longitude` (req), `radius_km` (0–50, default 2.0), `limit` |
| `GET /api/v1/transport/stops/{stop_id}` | Single stop detail | Path `stop_id` (UUID) |

### Nearby-Stop Search Behaviour
- Uses the Haversine distance formula exclusively against stops that have stored non-null `latitude` and `longitude`.
- Stops with missing coordinates are never fabricated or guessed; the response reports `excluded_missing_coordinates_count`.

---

## Protected Administrative Endpoints (`/api/v1/admin/transport`)

All administrative endpoints require `X-Admin-Token` (constant-time `secrets.compare_digest` against `ADMIN_API_TOKEN`).
- If `ADMIN_API_TOKEN` is unset: `403 Forbidden`.
- If `X-Admin-Token` is missing or invalid: `401 Unauthorized`.
- **Production Note:** `X-Admin-Token` is a development-phase mechanism and must be replaced with full administrator authentication and role-based access control (RBAC) before production deployment.

| Resource | Endpoints | Duplicate / Integrity Protection |
| :--- | :--- | :--- |
| Data Sources | `GET /sources`, `POST /sources` | Rejects duplicate `source_name` (`409`) |
| Agencies | `POST /agencies` | Rejects duplicate `name` (`409`) |
| Stops | `POST /stops`, `PUT /stops/{stop_id}` | Requires valid `source_id` (`404`), rejects duplicate `external_id` (`409`), supports `clear_coordinates=true` |
| Routes | `POST /routes`, `PUT /routes/{route_id}` | Validates `transport_mode` (`422`), `agency_id` & `source_id` (`404`), rejects duplicate `(agency_id, external_id)` (`409`) |
| Route Stops | `POST /routes/{route_id}/stops`, `PUT /route-stops/{route_stop_id}`, `DELETE /route-stops/{route_stop_id}` | Rejects duplicate `(route_id, stop_sequence)` (`409`) |
| Schedules | `POST /schedules`, `PUT /schedules/{schedule_id}`, `DELETE /schedules/{schedule_id}` | Validates `last_departure >= first_departure` and `effective_until >= effective_from` (`422`) |
| Fares | `POST /fares`, `PUT /fares/{fare_id}`, `DELETE /fares/{fare_id}` | Validates `maximum_distance >= minimum_distance` and `effective_until >= effective_from` (`422`) |
