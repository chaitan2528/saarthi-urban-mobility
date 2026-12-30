# Contributing to SAARTHI

Thank you for contributing to **SAARTHI** (`saarthi-urban-mobility`). Because multiple developers collaborate across frontend, backend, routing, data/GIS, and AI modules, follow these conventions to minimize conflicts and protect data integrity.

---

## 1. Workflow & Branching

1. **Never push directly to `main`** once team development begins (`PROPOSED` branch protection).
2. Create a short-lived feature branch from `main`:
   - `docs/<topic>` — documentation updates
   - `feat/<module>-<short-name>` — new features (e.g., `feat/planner-filters`)
   - `fix/<module>-<short-name>` — bug fixes
   - `test/<module>-<short-name>` — tests and fixtures
   - `chore/<topic>` — tooling, config, dependencies
3. Open a focused Pull Request (PR) linked to the relevant requirement ID (e.g., `FR-03`, `ACC-01`, `AI-02`) from [docs/02-requirements.md](docs/02-requirements.md).
4. **Update documentation** in the same PR whenever architecture, API contracts, database schema, or dependencies change.

---

## 2. Commit Message Convention (`PROPOSED`)

Follow Conventional Commits:

```text
<type>(<scope>): <imperative summary>
```

Examples:
- `docs(architecture): clarify NetworkX graph swap strategy`
- `feat(routing): enforce max_walk_distance_m constraint`
- `fix(map): escape community report popup text`
- `test(ai): verify fallback when Gemini times out`

---

## 3. Module Ownership & Conflict Avoidance

Keep changes scoped to the assigned module to prevent merge conflicts (see planned layout in [docs/05-architecture.md](docs/05-architecture.md)):

- Frontend feature slices live under `frontend/src/features/<feature>/`.
- Backend routers live under `backend/app/api/v1/<resource>.py`.
- Database schema changes **always** require a new Alembic migration—never edit merged migrations.
- Agree on shared API DTO changes in [docs/07-api-spec.md](docs/07-api-spec.md) before parallel frontend/backend edits.

---

## 4. Non-Negotiable Rules

1. **No secrets in Git:** Never commit `.env`, API keys, tokens, passwords, or private datasets. Use [.env.example](.env.example) for placeholder variable names only.
2. **No fabricated transit data:** Never commit invented schedules, routes, or fares labelled as `verified` or real-time. Follow [docs/03-data-strategy.md](docs/03-data-strategy.md).
3. **Explain new dependencies:** Every PR adding a package must note its purpose, license, and compatibility.
4. **Preserve working code:** Do not delete existing files or rewrite unrelated modules without team agreement.
5. **Respect attribution:** Maintain OpenStreetMap and data-source attribution on maps and docs.
6. **Tests & checks:** Run relevant linters, type checks, and tests (see [docs/09-testing-strategy.md](docs/09-testing-strategy.md)) before requesting review.

---

## 5. Documentation Labels

When editing Markdown docs, preserve these decision tags consistently:
- `CONFIRMED` — approved project requirement
- `PROPOSED` — recommended default pending team confirmation
- `OPEN DECISION` — requires stakeholder decision
