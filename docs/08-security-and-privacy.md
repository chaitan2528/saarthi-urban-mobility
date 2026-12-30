# 08 — Security, Privacy & Threat Model

> **Document Status:** Baseline Blueprint (Phase 4 / Phase 11)  
> **Depends On:** [02-requirements.md](02-requirements.md), [05-architecture.md](05-architecture.md), [06-database-schema.md](06-database-schema.md), [07-api-spec.md](07-api-spec.md)  
> **Policy:** [SECURITY.md](../SECURITY.md)

---

## 1. Security Posture Statement

SAARTHI follows defense-in-depth engineering practices suitable for a production-minded hackathon prototype. **No software system is completely unhackable**; the goal of this document is to eliminate high-impact vulnerabilities, minimize blast radius, protect user privacy, and verify controls before deployment.

---

## 2. Key Assets & Trust Boundaries

| Asset / Surface | Risk if Compromised | Protection Mechanism |
|---|---|---|
| `GEMINI_API_KEY` & DB credentials | Billing abuse, unauthorized data access | Backend `.env` / secret manager only; never in frontend bundle, Git, or logs |
| User passwords & sessions | Account takeover, privilege escalation | Argon2id/bcrypt hashing, secure tokens/cookies, rate limiting |
| Admin / moderator endpoints | Transit data poisoning, fake verified alerts | Server-side RBAC on every route + append-only `audit_logs` |
| Community report uploads | Malware hosting, DoS, XSS, EXIF location leaks | Extension + MIME + magic-byte check, `5 MB` cap, opaque UUID storage key, re-encode/strip EXIF |
| Gemini AI prompt boundary | Prompt injection, fabricated route claims, token exhaustion | Delimited prompt structure, strict Pydantic validation, no tool/DB write access, timeouts, rate limits |
| Commuter privacy | Tracking home/work travel patterns | No raw GPS history or `user_id` in `journey_search_logs`; coarse grid aggregation only |

---

## 3. Security Controls Checklist

### 3.1 Secrets & Configuration
- Load secrets strictly from environment variables via `pydantic-settings`.
- Commit only `.env.example` with empty/placeholder values.
- Never place backend secrets under Vite `VITE_*` prefixes (anything prefixed `VITE_` is embedded in client JavaScript).
- Enable pre-commit or CI secret scanning before public pushes.

### 3.2 Authentication & Authorization (`PROPOSED` pending `OD-07`)
- **Password hashing:** Argon2id (`argon2-cffi`) recommended; bcrypt acceptable fallback. Enforce minimum password length (`≥ 10` chars) and reject trivial inputs; never cap passwords artificially short.
- **Session / Token design (`OD-07`):**
  - *Option A (Recommended for SPA):* `HttpOnly`, `Secure`, `SameSite=Lax` cookies + CSRF token for state-changing requests.
  - *Option B:* Short-lived JWT access token (`≤ 15 min`, signed with strong `JWT_SECRET_KEY ≥ 32 bytes`) + rotated refresh token stored hashed in DB/HttpOnly cookie.
- **Authorization:** Every protected endpoint checks `current_user.role` server-side via FastAPI dependencies (`require_role("moderator", "admin")`). Hiding UI buttons is **never** considered security.
- **Anti-enumeration:** Return identical generic error messages for bad email vs. bad password on `/auth/login`.
- **Bootstrap admin:** Create initial admin via controlled CLI seed/env script—never hardcode default admin passwords in source code.

### 3.3 Input Validation & Injection Defense
- **SQL Injection:** Use SQLAlchemy parameterized ORM queries exclusively; prohibit string concatenation/f-strings in SQL statements.
- **XSS:** React escapes interpolated text by default; **forbid `dangerouslySetInnerHTML`**. Never render raw HTML from Gemini outputs or community reports. Sanitize/escape plain text inside Leaflet popup templates (never concatenate untrusted strings into raw HTML strings passed to `L.popup().setContent(...)`—prefer DOM text nodes / React popup rendering).
- **CSRF:** If cookies are used (`OD-07`), require `SameSite=Lax`/`Strict` plus anti-CSRF token header on mutating routes.
- **Mass assignment / unexpected fields:** Use Pydantic `model_config = ConfigDict(extra="forbid")` on request schemas.
- **Path traversal:** Never use user-provided filenames when reading/writing uploaded images.

### 3.4 File Upload Restrictions (Community Reports)
- Allowed extensions & MIME types: `.jpg`/`.jpeg` (`image/jpeg`), `.png` (`image/png`), `.webp` (`image/webp`). Reject `.svg`, HTML, PDF, and executables.
- Verify **file magic bytes** server-side (not just `Content-Type` header or filename extension).
- Max file size: `5 MB` (enforced before buffering whole file in memory).
- Re-encode image with Pillow (optional `PROPOSED`) to strip EXIF GPS metadata and neutralize polyglot payloads.
- Serve uploads from an isolated non-executable path with `Content-Disposition: inline` / `X-Content-Type-Options: nosniff` (or via signed object-storage URL).

### 3.5 AI-Specific Security (Gemini Integration)
- Cap user query length (e.g., `≤ 500` characters) to limit prompt-injection surface and token costs.
- Separate system instructions from untrusted user content clearly; instruct model to ignore embedded instruction overrides.
- Validate all structured AI outputs strictly via Pydantic before acting on them.
- **Never** let AI output trigger SQL, file I/O, role changes, or report verification.
- Guard outbound Gemini calls with timeouts (`10s`), concurrency limits, and per-IP/user rate limits to prevent billing exhaustion.
- Do not send sensitive user fields (email, password, auth headers, exact home labels) to Gemini.

### 3.6 API Rate Limiting & HTTP Security Headers
- Rate limit auth, journey planning, AI assistant, and report submission endpoints (`slowapi` or Redis-backed limiter once scaled).
- Recommended security headers via reverse proxy / FastAPI middleware:
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: geolocation=(self), camera=(), microphone=()`
  - `Content-Security-Policy` tuned to allow only self + configured OSM tile domain + required fonts (no unsafe inline scripts in production)
  - `Strict-Transport-Security` (enabled over HTTPS in production)
- Restrict `CORS_ALLOWED_ORIGINS` explicitly to trusted frontend origins.

### 3.7 Logging & Diagnostics
- Never log passwords, JWTs, cookies, `Authorization` headers, `GEMINI_API_KEY`, or full stack traces in client responses.
- Log security-relevant events: failed logins (without submitted password), role denials (`403`), rate limit hits (`429`), rejected uploads, admin mutations, and AI validation rejections.

---

## 4. Threat Model Summary

| Threat (STRIDE) | Example Scenario | Primary Mitigation | Residual Risk / Follow-Up |
|---|---|---|---|
| **Spoofing** | Attacker guesses admin password or replays stolen JWT | Argon2id, rate limit, short-lived tokens, generic auth errors | Add MFA for admin post-MVP |
| **Tampering** | Malicious commuter alters route fare via API | RBAC on admin routes, Pydantic `extra="forbid"`, `audit_logs` | Multi-approver review for official fare edits |
| **Information Disclosure** | Secret key leaked via `VITE_` env or verbose traceback | Strict env separation, `APP_ENV=production` hides tracebacks, secret scan | Rotate keys immediately if exposed |
| **Denial of Service** | Bot floods `/assistant/plan` burning Gemini quota | Strict per-IP rate limits, `500`-char cap, daily quota guard, timeouts | Add CDN/WAF in public deployment |
| **Elevation of Privilege** | Client sends `role: "admin"` during `/auth/register` | Server ignores/rejects `role` field on registration; assigns `commuter` | Automated RBAC regression tests |
| **Data Poisoning / Misinfo** | Spam reports flood public updates feed | `pending_review` default, moderation queue, `community_reported` badge | Add CAPTCHA/account verification if spam rises |
| **XSS via Leaflet Popups** | Report description `<img onerror=...>` renders in map popup | Escape / render via React text nodes, CSP header | Automated XSS payload tests |

---

## 5. Privacy Commitments

- Minimal data collection: Email + display name only for accounts; browsing and planning work anonymously.
- Geolocation permission (if user clicks *Use my location*) is requested strictly on user gesture, processed client-side to fill coordinates, and **never** silently stored.
- Aggregate analytics (`journey_search_logs`) omit `user_id`, IP address, and exact coordinates.

---

## 6. Pre-Deployment Security Verification (Phase 11)

- [ ] Dependency vulnerability audit (`pip-audit` / `npm audit`).
- [ ] Secret scan on full Git history before publishing repo.
- [ ] Auth/RBAC automated test suite verifies `401`/`403` on all privileged routes.
- [ ] Upload rejection tests cover `.svg`, disguised executables, and oversized (`> 5 MB`) payloads.
- [ ] Prompt-injection & malformed-JSON test cases confirm Gemini validator fails closed.
- [ ] Frontend production bundle searched to confirm zero backend secrets present.
- [ ] Leaflet popup rendering verified safe against `<script>` / `<img onerror>` payloads.
