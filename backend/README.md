# SAARTHI Backend

FastAPI + PostgreSQL 17 backend for **SAARTHI** (Chhatrapati Sambhajinagar, Maharashtra, India).

## Setup

1. Create and activate a virtual environment inside `backend/`:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Create `.env` from `.env.example` and configure PostgreSQL credentials (plus optional `ADMIN_API_TOKEN` for protected admin endpoints):
   ```powershell
   Copy-Item .env.example .env
   ```

3. Ensure the `saarthi` database and dedicated user exist in PostgreSQL 17, then run all migrations:
   ```powershell
   alembic upgrade head
   ```

4. Start the API server:
   ```powershell
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

5. Open interactive Swagger docs at `http://127.0.0.1:8000/docs`.

6. Run automated tests:
   ```powershell
   pytest -v
   ```

---

## Implemented API Endpoints

### Core & Dashboard
- `GET /` — API welcome metadata
- `GET /health` — Verifies FastAPI and live PostgreSQL connectivity
- `GET /api/v1/dashboard/stats` — Returns live row counts from PostgreSQL

### Journey Planning (`Phase 2`)
- `POST /api/v1/journeys/plan` — Geocodes locations (Nominatim), fetches road estimates (OSRM), evaluates accessibility records, and ranks options
- `GET /api/v1/journeys/status`
- `GET /api/v1/journeys/providers`

### Accessibility Intelligence (`Phase 3`)
- `GET /api/v1/accessibility/status`
- `GET /api/v1/accessibility/locations`
- `GET /api/v1/accessibility/locations/{location_id}`
- `POST /api/v1/accessibility/assess`
- `PUT /api/v1/accessibility/locations/{location_id}` *(Protected by `X-Admin-Token`)*

### Community Reporting & Issue Management (`Phase 4`)
- `GET /api/v1/reports/status`
- `POST /api/v1/reports/` — Submit a report (`multipart/form-data`) with optional image
- `GET /api/v1/reports/` — Paginated public feed (`limit`, `offset`, `category`, `status`, `q`)
- `GET /api/v1/reports/{report_id}` — Public report detail (omits `reporter_contact` and internal storage keys)
- `GET /api/v1/reports/admin` *(Protected by `X-Admin-Token`)* — Admin list with `reporter_contact` and `status_history`
- `PATCH /api/v1/reports/{report_id}/status` *(Protected by `X-Admin-Token`)* — Transition report lifecycle status

### AI Intelligence & Multilingual Assistant (`Phase 5`)
- `GET /api/v1/ai/status` — Reports Gemini configuration status, active model, supported languages, and limits (never exposes `GEMINI_API_KEY`)
- `POST /api/v1/ai/interpret-journey` — Extracts validated journey preferences from English, Hindi, or Marathi natural-language text
- `POST /api/v1/ai/plan-journey` — Orchestrates Gemini interpretation → Pydantic validation → deterministic `plan_journey()` → grounded Gemini explanation
- `POST /api/v1/ai/classify-report` — Advisory report categorization (`advisory_only: true`, `requires_human_review: true`)

---

## Gemini AI Configuration & Guardrails

### Environment Variables
- `GEMINI_API_KEY` — Google Gemini API key (backend-only; never expose to frontend or Git)
- `GEMINI_MODEL=gemini-2.5-flash` — Configurable Gemini model identifier
- `GEMINI_BASE_URL=https://generativelanguage.googleapis.com/v1beta`
- `GEMINI_TIMEOUT_SECONDS=10.0` — HTTP timeout per Gemini call
- `AI_RATE_LIMIT_PER_MINUTE=15` — Requests per minute per client IP
- `AI_MAX_INPUT_LENGTH=500` — Character cap applied before prompt assembly

### Supported Languages
- English (`en`), Hindi (`hi`), and Marathi (`mr`), plus `preferred_language: "auto"` for automatic detection.
- Structured JSON keys, coordinates, IDs, and status codes (`estimated`, `unknown`, `verified`) remain language-independent. Translation quality is best-effort and not guaranteed perfect.

### Workflows & Safety
- **Journey interpretation (`POST /api/v1/ai/plan-journey`):** Gemini extracts preferences only; missing `origin` or `destination` returns `status: "needs_clarification"` without inventing locations. Actual routing, fares (`null` when unavailable), and accessibility checks run strictly in deterministic backend services.
- **Report classification (`POST /api/v1/ai/classify-report`):** Suggestions are strictly advisory and never verify, resolve, or alter database report statuses.
- **Prompt-injection & error handling:** Untrusted text is sanitized and wrapped in `<untrusted_user_input>` delimiters; all model outputs pass strict `extra="forbid"` Pydantic validation (`502` on malformed output, `503` on missing key/quota, `504` on timeout).
- **Rate-limiting note:** The initial `SlidingWindowRateLimiter` is process-local (in-memory per client IP) and should be replaced with a shared Redis store if running multiple backend server workers.

---

## Community Report Lifecycle

New citizen submissions always start at `submitted`. Allowed transitions:

- `submitted` → `under_review`, `verified`, `rejected`
- `under_review` → `verified`, `in_progress`, `resolved`, `rejected`
- `verified` → `in_progress`, `resolved`, `rejected`
- `in_progress` → `resolved`, `rejected`
- `resolved` → *(terminal)*
- `rejected` → `under_review`

Every submission and status change appends an immutable row to `report_status_history`.

### Supported Categories
`damaged_roads`, `broken_footpaths`, `missing_wheelchair_ramps`, `blocked_pedestrian_pathways`, `inaccessible_bus_stops`, `missing_tactile_paving`, `unsafe_pedestrian_crossings`, `other`

### Example: Submit Report (`POST /api/v1/reports/`)
Form fields (`multipart/form-data`):
- `category`: `broken_footpaths`
- `title`: `Broken pavement near bus shelter`
- `description`: `Large uneven slab blocking footpath access.`
- `location_name`: `Kranti Chowk`
- `latitude`: `19.8762` (optional, must pair with `longitude`)
- `longitude`: `75.3433` (optional)
- `reporter_name`: `A. Kulkarni` (optional)
- `reporter_contact`: `private@example.com` (optional — stored for admin follow-up only, never returned on public endpoints)
- `image`: optional `.jpg`, `.jpeg`, `.png`, or `.webp` file

### Example: Admin Status Update (`PATCH /api/v1/reports/{report_id}/status`)
Header: `X-Admin-Token: <your-configured-ADMIN_API_TOKEN>`
```json
{
  "status": "under_review",
  "updated_by": "moderator_1",
  "note": "Queued for field verification."
}
```

---

## Image Upload Configuration

- `UPLOAD_DIR=./uploads` — Directory where validated images are stored with server-generated UUID filenames (not publicly mounted).
- `MAX_UPLOAD_SIZE_BYTES=5242880` — `5 MB` default ceiling.
- Images are validated by extension, bounded stream size, and file magic bytes (JPEG, PNG, WEBP).

## Administrative Authentication

Protected admin endpoints (`PUT /api/v1/accessibility/locations/{location_id}`, `GET /api/v1/reports/admin`, `PATCH /api/v1/reports/{report_id}/status`) require the `X-Admin-Token` header matching `ADMIN_API_TOKEN` in `backend/.env`. When `ADMIN_API_TOKEN` is left empty, administrative write/admin endpoints return `403 Forbidden`.
