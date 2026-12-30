# 04 — UI/UX Planning, Accessibility & Wireframes

> **Document Status:** Baseline Blueprint (Phase 3)  
> **Depends On:** [01-project-overview.md](01-project-overview.md), [02-requirements.md](02-requirements.md), [03-data-strategy.md](03-data-strategy.md)  
> **Related Docs:** [05-architecture.md](05-architecture.md), [07-api-spec.md](07-api-spec.md)

---

## 1. Design Philosophy & Visual Direction

SAARTHI targets a **modern smart-city civic technology** aesthetic—calm, legible, trustworthy, and mobile-first. Every visual choice serves commuter comprehension rather than decoration.

### Do (`CONFIRMED`)
- Clean, readable typography (e.g., Inter / Noto Sans + Noto Sans Devanagari if Marathi/Hindi enabled under `OD-01`).
- Consistent spacing scale (4px / 8px grid via Tailwind CSS).
- Strong figure-ground hierarchy so route options, fares, durations, transfers, and reliability badges are scannable within 2 seconds.
- Restrained, purposeful transitions (respecting `prefers-reduced-motion`).
- Mobile-first layouts (`360px` baseline) scaling gracefully to tablet and desktop split-pane views.
- High-contrast semantic colors meeting **WCAG 2.1 AA** (≥ 4.5:1 normal text, ≥ 3:1 large text & UI boundaries).

### Avoid (`CONFIRMED`)
- Heavy gradients, glassmorphism clutter, or neon "AI hype" visuals.
- Excessive animations or auto-playing widgets.
- Overcrowded dashboards or walls of raw text.
- Relying **solely** on color to distinguish modes or reliability statuses (always pair color with icons/patterns and text labels).

---

## 2. Design Tokens (`PROPOSED`)

| Token Category | Role | Suggested Direction | Notes |
|---|---|---|---|
| Surface / Background | App canvas & cards | Crisp off-white (`#F8FAFC`) / white (`#FFFFFF`) with clear borders (`#CBD5E1`) | Supports high-contrast theme toggle (`#000000` / `#FFFFFF` / high-contrast accent) |
| Primary Brand | Primary actions, focus rings | Deep civic teal/blue (e.g., `#0F4C81` / `#0E7490`) | Verify exact contrast ratio ≥ 4.5:1 on white before coding |
| Text Hierarchy | Primary / secondary | Slate 900 (`#0F172A`) / Slate 600 (`#475569`) | Never use low-contrast gray for fares or provenance |
| Status: `verified` | Authoritative data | Forest green icon + label + solid border | Text always explicitly says **Verified** |
| Status: `scheduled` | Static timetable | Civic blue icon + label | Text always explicitly says **Scheduled** |
| Status: `estimated` | Heuristic calculation | Amber icon + label + outline border | Text always explicitly says **Estimated** |
| Status: `community_reported` | Crowdsourced note | Deep purple/orange icon + dashed border | Text always explicitly says **Community Reported** |
| Status: `unavailable` | Missing/unknown info | Neutral slate icon + label | Text always explicitly says **Unavailable** |
| Mode Representation | Map lines & chips | Distinct color **+ line dash pattern + icon + text label** | Ensures legibility for color-blind commuters |

---

## 3. Information Architecture & Route Map

```mermaid
flowchart TD
    APP[SAARTHI Web App] --> HOME["/  Smart Journey Planner (P0)"]
    APP --> EXP["/explore  Public Transport Explorer (P2)"]
    APP --> UPD["/updates  Updates & Community Reports (P2)"]
    APP --> PREF["/settings  Accessibility & Language (P0/P1)"]
    APP --> AUTH["/login & /register  Account (P2)"]
    APP --> ADMIN["/admin  Admin Dashboard (P2, RBAC)"]

    HOME --> COMP["Journey Comparison Drawer / Cards"]
    HOME --> DETAIL["Step-by-Step Itinerary + Map Highlight"]
    HOME --> AI["AI Mobility Assistant Sheet (P1)"]
    EXP --> STOP["Stop Detail View"]
    EXP --> ROUTE["Route Detail View"]
    UPD --> SUBMIT["Submit Report Form"]
    ADMIN --> MOD["Moderation Queue"]
    ADMIN --> DATA["Dataset & Provenance Manager"]
    ADMIN --> AN["Aggregate Analytics"]
```

### Primary Navigation (`PROPOSED`)
- **Desktop:** Clean top navigation bar (`Plan`, `Explore`, `Updates`, `Accessibility`, `Sign In` / `Admin` if authorized).
- **Mobile (`< 768px`):** Compact header + bottom tab bar with 4 primary destinations (`Plan`, `Explore`, `Updates`, `Profile/A11y`) to keep thumb reach ergonomic.

---

## 4. Core Wireframes (Low-Fidelity)

### 4.1 Smart Journey Planner — Desktop Split View (`/` — P0)

```text
+----------------------------------------------------------------------------------+
| [SAARTHI]   Plan | Explore | Updates    [Lang: EN v] [High Contrast] [Sign In]   |
+----------------------------------------------------------------------------------+
| (! Prototype Notice: Shows when demo fixtures are active — non-dismissable)      |
+------------------------------------+---------------------------------------------+
| JOURNEY PLANNER PANEL (420px)      | INTERACTIVE LEAFLET / OSM MAP (Flex)        |
|                                    |                                             |
| [o] From: Search stop/landmark...  |           (Origin Marker)                   |
|     [Use map pin] [Swap ↑↓]        |                 \                           |
| [■] To:   Search stop/landmark...  |            ~~~ walk (dashed) ~~~            |
|                                    |                 \                           |
| [Fastest] [Cheapest] [Accessible]  |            ==== city_bus ====               |
| [v Accessibility Filters (2)]      |                   (Transfer Hub)            |
|   [x] Step-free preferred          |                 /                           |
|   [x] Max walk: 500 m              |            ---- shared_auto ----            |
|                                    |                   \                         |
| [        Find Journeys         ]   |              (Destination Marker)           |
| [✨ Ask in plain language (AI) ]   |                                             |
|------------------------------------|  [Legend: Mode & Status] [+][-][Recenter]   |
| RESULTS (3 options found)          |  © OpenStreetMap contributors               |
|                                    +---------------------------------------------+
| +--------------------------------+ | Compare Selected (2) -> opens side-by-side  |
| | 1. Recommended  [Estimated]    | | panel below or in modal                     |
| | ~32–40 min | ₹15–₹25 | 1 xfer  | +---------------------------------------------+
| | [Walk] > [Bus] > [Walk]        |
| | A11y: Ramp status unavailable  |
| | [Compare] [View Full Steps]    |
| +--------------------------------+
| +--------------------------------+
| | 2. Lower Cost   [Scheduled]    |
| | ...                            |
| +--------------------------------+
+------------------------------------+
```

### 4.2 Smart Journey Planner — Mobile Stacked View (`360px` — P0)

```text
+------------------------------+
| SAARTHI     [A11y] [EN] [≡]  |
+------------------------------+
| (! Data status notice if any)|
+------------------------------+
| From [Search stop...       ] |
| To   [Search stop...       ] |
| [Filters (2)]  [AI Ask ✨]   |
| [      Find Journeys       ] |
+------------------------------+
| Toggle: [ List ]  [ Map ]    |
+------------------------------+
| Option 1        [Estimated]  |
| ~32–40 min · ₹15–₹25 · 1 xf  |
| Walk 300m > Bus > Walk 150m  |
| A11y: Partial / Unverified   |
| [Compare]     [View Steps]   |
+------------------------------+
| Option 2        [Scheduled]  |
| ...                          |
+------------------------------+
| [Plan] [Explore] [Updates]   |
+------------------------------+
```

*Why a List/Map toggle on mobile?* Commuters on `360px` screens struggle when a tiny map pushes journey cards off-screen. Defaulting to **List** with a one-tap **Map** toggle keeps text-first accessibility and fast scanning intact.

### 4.3 Journey Comparison View (`P0`)

Displayed as a responsive table (desktop) or swipeable/stacked cards (mobile) comparing 2–4 options:

| Attribute | Option 1 | Option 2 | Option 3 |
|---|---|---|---|
| Overall Data Status | `Estimated` | `Scheduled` | `Community Reported` note |
| Duration Range | `32–40 min` | `45–52 min` | `25–35 min` |
| Fare Range (`INR`) | `₹15–₹25` | `₹10–₹15` | `₹40–₹60` |
| Transfers | `1` | `0` | `1` |
| Total Walking | `450 m` | `780 m` | `200 m` |
| Accessibility Match | `Unverified` (warn) | `Step-free (verified)` | `Not wheelchair friendly` |
| Modes Used | Walk → Bus → Walk | Walk → Bus → Walk | Walk → Auto → Walk |

### 4.4 AI Mobility Assistant Sheet (`P1`)

- Invoked from the planner without hiding deterministic controls.
- Shows a clear helper note: *"AI helps interpret your request and explain results. Routes, fares, and availability are calculated by SAARTHI's routing engine."*
- Flow:
  1. User types natural-language query (e.g., *"Lowest cost option with less walking to railway station"*).
  2. UI displays **interpreted filters as editable chips** (e.g., `Destination: ...`, `Preference: Cheapest`, `Reduced walking`) so the commuter can verify/adjust before or after search.
  3. Renders the exact same authoritative journey cards underneath the concise AI explanation.
  4. If Gemini is unavailable, displays a calm banner: *"Assistant is temporarily unavailable. You can still plan journeys using the search form above."*

### 4.5 Public Transport Explorer (`/explore` — P2)

- Search & filter bar (mode chips, accessibility filter, `data_status` filter).
- Route list cards showing route label, mode, stop count, `data_status`, and `last_updated_at`.
- Clicking a route reveals ordered stops on map + text list, static headway/schedule **only if available**, and fare rule summary.

### 4.6 Updates & Community Reporting (`/updates` — P2)

- Two clearly separated tabs/sections: **Official / Verified Updates** and **Community Reports (Unverified / Under Review)**.
- Submit Report form: category selector, affected stop/route (optional), description (character counter), optional map pin, optional image upload (`JPG/PNG/WebP`, max `5 MB` with clear privacy note), and explicit disclaimer that submissions undergo review.

### 4.7 Admin Dashboard (`/admin` — P2)

- Accessible only to `moderator` / `admin` (guarded by backend RBAC, not just hidden nav links).
- Three focused tabs (avoiding overcrowded mega-dashboards):
  1. **Moderation Queue:** Pending community reports, AI-suggested category/severity badge (marked *Advisory*), approve/verify/reject actions.
  2. **Data & Provenance:** Source inventory table, `data_status` coverage breakdown, stale dataset flags, graph rebuild button.
  3. **Mobility Analytics:** Clean aggregate cards/charts — search counts, top corridors, accessibility filter usage, data gaps.

---

## 5. Accessibility & Inclusive UX Checklist (`ACC-01` to `ACC-05`)

- [ ] Skip-to-content link as first focusable element on every page.
- [ ] Single `<h1>` per page with logical heading order (`h2`, `h3`).
- [ ] All form inputs have explicit `<label>` associations (never placeholder-only).
- [ ] Journey search results and errors announced via `aria-live="polite"` / `role="alert"`.
- [ ] Leaflet map container has descriptive `aria-label` and an accessible text-itinerary alternative placed right beside/below it.
- [ ] Interactive controls meet minimum `44×44 px` touch target size on mobile.
- [ ] High-contrast mode toggle and persistent `localStorage` accessibility preferences.
- [ ] All `data_status` and mode badges communicate via **icon + text label** (never color alone).
- [ ] Modal/drawer focus trapping and `Escape` key dismissal.
- [ ] Respects `prefers-reduced-motion: reduce`.

---

## 6. Empty, Loading, Partial & Error States

| State | Expected UI Behavior |
|---|---|
| Loading routes | Skeleton cards + `aria-busy="true"` + cancelable request |
| No route found | Clear explanation (outside network / constraint too strict) + one-click suggestion (e.g., *Relax step-free requirement to include unverified stops*) |
| Accessibility data missing | Explicit neutral notice: *"Accessibility has not been verified for one or more stops on this route. Please check on-ground conditions."* |
| Fare data missing | Render `Fare unavailable` rather than `₹0` or blank |
| AI timeout / failure | Keep deterministic planner active; show concise fallback message |
| Map tile load failure | Show clean fallback message on map panel while keeping full text itinerary usable |
| Rate limited (`429`) | Inform user politely with retry window |

---

## 7. Open Decisions

| ID | Question | Status |
|---|---|---|
| `OD-01` | Exact MVP language switcher set (`EN` vs. `EN/MR` vs. `EN/MR/HI`) and font loading strategy | `OPEN DECISION` |
| `OD-13` | Include dark mode in MVP or prioritize Light + High-Contrast mode first? (`PROPOSED`: Light + High-Contrast first) | `OPEN DECISION` |
