# 07 — REST API Specification

> **Document Status:** Baseline Blueprint (Phase 4 / Phase 6)  
> **Depends On:** [02-requirements.md](02-requirements.md), [03-data-strategy.md](03-data-strategy.md), [05-architecture.md](05-architecture.md), [06-database-schema.md](06-database-schema.md)  
> **Related Docs:** [08-security-and-privacy.md](08-security-and-privacy.md)

---

## 1. General Conventions

- **Base Path:** `/api/v1`
- **Format:** UTF-8 JSON (`application/json`), except report attachment upload (`multipart/form-data`).
- **Auto Documentation:** FastAPI OpenAPI / Swagger UI at `/docs` (recommended disabled or admin-gated in strict production).
- **Timestamps:** ISO 8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`).
- **Coordinates:** `{ "lat": 19.8762, "lon": 75.3433 }` (WGS 84, `EPSG:4326`). Note: JSON objects use explicit `lat`/`lon` keys to prevent axis-order confusion; GeoJSON geometries follow RFC 7946 `[lon, lat]` order.
- **Currency:** Integer paise (`min_paise`, `max_paise`) + `currency: "INR"`.
- **Pagination:** Query params `limit` (default `20`, max `100`) and `offset` (default `0`); response includes `items`, `total`, `limit`, `offset`.
- **Correlation Header:** Every response returns `X-Request-ID`.

---

## 2. Standard Error Envelope

All `4xx`/`5xx` errors return:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable explanation safe for display.",
    "details": [
      { "field": "origin", "issue": "Provide either stop_id or valid lat/lon." }
    ],
    "request_id": "req_01J..."
  }
}
```

### Standard Error Codes

| HTTP Status | `error.code` | Meaning |
|---|---|---|
| `400` | `BAD_REQUEST` | Malformed request or impossible domain combination |
| `401` | `UNAUTHORIZED` | Missing, expired, or invalid authentication credentials |
| `403` | `FORBIDDEN` | Authenticated role lacks permission |
| `404` | `NOT_FOUND` | Requested resource does not exist |
| `409` | `CONFLICT` | Duplicate email or conflicting resource state |
| `413` | `PAYLOAD_TOO_LARGE` | Upload exceeds size limit (`5 MB`) |
| `415` | `UNSUPPORTED_MEDIA_TYPE` | Disallowed file extension or MIME/magic bytes |
| `422` | `VALIDATION_ERROR` | Schema/constraint validation failure |
| `429` | `RATE_LIMITED` | Rate limit exceeded (`Retry-After` header included) |
| `500` | `INTERNAL_ERROR` | Unexpected server error (no stack trace returned) |
| `503` | `SERVICE_UNAVAILABLE` | Required dependency (DB/routing graph) unavailable |

---

## 3. Shared Provenance Object

Embedded across stop, route, fare, update, and journey leg responses:

```json
{
  "data_status": "estimated",
  "source_name": "Source display label",
  "source_url": null,
  "is_demo_fixture": false,
  "last_updated_at": "2026-12-01T08:00:00Z",
  "disclaimer": "Calculated from distance assumptions; static schedule unavailable."
}
```

---

## 4. Endpoint Summary Matrix

| Group | Method & Path | Auth / Role | Rate Limit (`PROPOSED`) | Purpose |
|---|---|---|---|---|
| Health | `GET /health/live` | Public | None / high | Process liveness probe |
| Health | `GET /health/ready` | Public | High | DB, PostGIS & graph readiness |
| Auth | `POST /auth/register` | Public | `5 / min / IP` | Register `commuter` account |
| Auth | `POST /auth/login` | Public | `10 / min / IP` | Authenticate user |
| Auth | `POST /auth/logout` | Authenticated | `30 / min` | Invalidate session / refresh token |
| Auth | `GET /auth/me` | Authenticated | `60 / min` | Current user & preferences |
| Auth | `PUT /auth/me/preferences` | Authenticated | `30 / min` | Update accessibility & language prefs |
| Planner (P0) | `GET /stops/search` | Public | `60 / min` | Autocomplete / search stops |
| Planner (P0) | `GET /stops/nearby` | Public | `60 / min` | PostGIS radius lookup |
| Planner (P0) | `POST /journeys/plan` | Public | `30 / min / IP` | Deterministic multimodal planning |
| Assistant (P1) | `POST /assistant/plan` | Public | `10 / min / IP` | Gemini NL intent → deterministic plan → optional explanation |
| Assistant (P1) | `POST /assistant/explain` | Public | `15 / min / IP` | Grounded explanation for a prior plan payload |
| Explorer (P2) | `GET /routes` | Public | `60 / min` | Paginated route catalog with filters |
| Explorer (P2) | `GET /routes/{route_id}` | Public | `60 / min` | Route detail, stops, schedules, fares |
| Explorer (P2) | `GET /stops/{stop_id}` | Public | `60 / min` | Stop detail, modes, accessibility, alerts |
| Updates (P2) | `GET /updates` | Public | `60 / min` | Official updates + active approved community reports |
| Reports (P2) | `POST /reports` | `commuter` *(see `OD-06`)* | `5 / min / user` | Submit community report (optional image) |
| Reports (P2) | `GET /reports/mine` | `commuter` | `30 / min` | List own submitted reports |
| Admin (P2) | `GET /admin/reports` | `moderator`, `admin` | `60 / min` | Moderation queue |
| Admin (P2) | `PATCH /admin/reports/{report_id}` | `moderator`, `admin` | `30 / min` | Verify, resolve, publish unverified, or reject |
| Admin (P2) | `GET /admin/data-sources` | `admin` | `60 / min` | Source registry & freshness coverage |
| Admin (P2) | `POST /admin/data-sources` | `admin` | `20 / min` | Register new data source |
| Admin (P2) | `POST /admin/stops` / `PATCH /admin/stops/{id}` | `admin` | `30 / min` | Manage stop & accessibility metadata |
| Admin (P2) | `POST /admin/routes` / `PATCH /admin/routes/{id}` | `admin` | `30 / min` | Manage route metadata |
| Admin (P2) | `POST /admin/updates` | `moderator`, `admin` | `20 / min` | Publish official transport update |
| Admin (P2) | `POST /admin/routing/rebuild` | `admin` | `5 / min` | Rebuild in-memory NetworkX graph |
| Admin (P2) | `GET /admin/analytics/summary` | `admin` | `30 / min` | Aggregate non-PII mobility metrics |

---

## 5. Key Endpoint Contracts

### 5.1 `POST /api/v1/journeys/plan` (P0 Core)

**Request:**

```json
{
  "origin": { "stop_id": "uuid-optional", "lat": 19.8762, "lon": 75.3433 },
  "destination": { "stop_id": "uuid-optional", "lat": 19.8601, "lon": 75.3112 },
  "optimization": "balanced",
  "allowed_modes": ["walk", "city_bus", "shared_auto", "auto_rickshaw"],
  "departure_time": null,
  "accessibility": {
    "wheelchair_accessible": false,
    "step_free_preferred": true,
    "reduced_walking": true,
    "max_walk_distance_m": 600,
    "seating_priority_needed": false,
    "fewer_transfers": true
  },
  "max_options": 4
}
```

*Validation notes:*
- Each of `origin` and `destination` must provide either `stop_id` OR both `lat` and `lon`.
- `optimization` enum: `fastest` | `cheapest` | `fewest_transfers` | `most_accessible` | `balanced`.
- `max_options`: integer `1..5`.
- `departure_time`: optional ISO 8601 UTC string; if `null`, planner uses mode-average/static timing and states it explicitly.

**Response (`200 OK`):** *(Illustrative schema structure — values are placeholders showing contract shape, not real route data.)*

```json
{
  "request_id": "req_01J...",
  "demo_fixtures_active": false,
  "generated_at": "2026-12-30T05:50:00Z",
  "status": "ok",
  "notice": null,
  "options": [
    {
      "option_id": "opt_1",
      "label": "Balanced",
      "overall_data_status": "estimated",
      "duration_min_sec": 1920,
      "duration_max_sec": 2400,
      "total_distance_m": 6400,
      "total_walk_distance_m": 450,
      "transfer_count": 1,
      "fare": {
        "min_paise": 1500,
        "max_paise": 2500,
        "currency": "INR",
        "data_status": "estimated",
        "note": "Sum of per-boarding rules; verify on board."
      },
      "accessibility_summary": {
        "status": "unverified",
        "warnings": ["Accessibility status is unavailable for one or more stops."]
      },
      "legs": [
        {
          "sequence": 1,
          "mode": "walk",
          "route_id": null,
          "route_label": null,
          "from": { "stop_id": null, "name": "Selected Origin", "lat": 19.8762, "lon": 75.3433 },
          "to": { "stop_id": "uuid", "name": "Stop Name", "lat": 19.8770, "lon": 75.3440 },
          "distance_m": 300,
          "duration_min_sec": 210,
          "duration_max_sec": 270,
          "fare": { "min_paise": 0, "max_paise": 0, "currency": "INR", "data_status": "verified" },
          "geometry": { "type": "LineString", "coordinates": [[75.3433, 19.8762], [75.3440, 19.8770]] },
          "provenance": {
            "data_status": "estimated",
            "source_name": "Distance-based walk estimate",
            "source_url": null,
            "is_demo_fixture": false,
            "last_updated_at": "2026-12-30T05:50:00Z",
            "disclaimer": "Straight-line detour heuristic; sidewalk status unavailable."
          }
        }
      ]
    }
  ]
}
```

When no valid journey exists: return `200 OK` with `"status": "no_route_found"`, `"options": []`, and an actionable `"notice"` (e.g., `"No route satisfies wheelchair_accessible=true with verified data. Relax filter to view routes with unverified accessibility."`).

### 5.2 `POST /api/v1/assistant/plan` (P1 AI Layer)

**Request:**

```json
{
  "query": "Low cost option with less walking from Kranti Chowk to railway station",
  "language": "en",
  "include_explanation": true
}
```

**Response (`200 OK`):**

```json
{
  "request_id": "req_01J...",
  "assistant_status": "ok",
  "interpreted_intent": {
    "origin_text": "Kranti Chowk",
    "destination_text": "railway station",
    "resolved_origin_stop_id": "uuid-or-null",
    "resolved_destination_stop_id": "uuid-or-null",
    "optimization": "cheapest",
    "accessibility": { "reduced_walking": true },
    "confidence": 0.88,
    "clarifying_question": null
  },
  "journey_result": { "...same schema as /journeys/plan..." },
  "explanation": {
    "text": "Option 1 has the lowest estimated fare range...",
    "grounded_option_ids": ["opt_1"],
    "disclaimer": "AI summary based strictly on SAARTHI routing output."
  }
}
```

Possible `assistant_status` values: `ok` | `needs_clarification` | `unavailable_fallback` | `validation_rejected`.  
On `unavailable_fallback` (e.g., Gemini outage or timeout), return `200 OK` with a calm user-facing message so the frontend falls back cleanly to standard form planning.

### 5.3 `POST /api/v1/reports` (P2 Community Reporting)

Accepts `multipart/form-data`:
- `category`: `report_category_enum`
- `description`: string (`10–1500` chars)
- `stop_id`: optional UUID
- `route_id`: optional UUID
- `lat`, `lon`: optional coordinates (must appear together and lie within city bounding box)
- `image`: optional single file (`image/jpeg`, `image/png`, `image/webp`; max `5 MB`; magic-byte verified)

Returns `201 Created` with `status: "pending_review"`, `data_status: "community_reported"`, and server-assigned `id` (never echoing internal storage paths).

### 5.4 `PATCH /api/v1/admin/reports/{report_id}` (P2 Moderation)

Requires `moderator` or `admin`. Body accepts `status` (`published_unverified` | `verified` | `resolved` | `rejected`) and optional `review_note`. Promoting to `verified` automatically updates `data_status` to `verified` and records `reviewed_by` + `reviewed_at` + `audit_logs` entry.

---

## 6. CORS & Security Headers

- Allowlist explicit origins via `CORS_ALLOWED_ORIGINS` (never `*` with credentials).
- Expose `X-Request-ID` and `Retry-After` headers.
- All endpoints enforce strict Pydantic input validation (unknown fields rejected via `extra="forbid"` on write/command DTOs).
- Full security controls are documented in [08-security-and-privacy.md](08-security-and-privacy.md).

---

## 7. Open Decisions

| ID | Topic | Status |
|---|---|---|
| `OD-06` | Require auth on `POST /reports` vs. rate-limited anonymous submissions | `OPEN DECISION` |
| `OD-07` | Cookie-based session vs. JWT Bearer + refresh token endpoint (`/auth/refresh`) | `OPEN DECISION` |
| `OD-18` | Add `/api/v1/saved-places` CRUD endpoints in MVP or defer post-hackathon? | `OPEN DECISION` |
