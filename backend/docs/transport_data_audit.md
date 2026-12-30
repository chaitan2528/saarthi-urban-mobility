# Chhatrapati Sambhajinagar Public Transport Data Audit (`Phase 6.2`)

> **Audit Date:** 2026-12-30  
> **Target City:** Chhatrapati Sambhajinagar (formerly Aurangabad), Maharashtra, India  
> **Schema Reference:** [public_transport_data_architecture.md](public_transport_data_architecture.md)  
> **Policy:** No routes, stops, coordinates, schedules, fares, or accessibility claims are fabricated in this audit.

---

## 1. Executive Summary

Public city bus services in **Chhatrapati Sambhajinagar** operate under the **Chhatrapati Sambhajinagar Municipal Corporation (CSMC)** and its Smart Cities Special Purpose Vehicle, **Aurangabad Smart City Development Corporation Limited (ASCDCL)**, branded as **Majhi Smart Bus** (*Mazi Smart Bus*).

Key audit findings as of **2026-12-30**:
- **No public machine-readable dataset exists:** Neither CSMC, ASCDCL, nor MSRTC publishes an open static **GTFS** feed, **GTFS-Realtime** feed, or public **Vehicle Tracking System (VTS) REST API**.
- **Published route & timetable data is historical/fragmented:** ASCDCL's portal documents the original ~27-route network (launched January 2019 with MSRTC) and sample route timings, while 2025–2026 news reports document new AC e-bus inductions (Olectra / Evey Trans from Jadhavwadi depot), **PM-eBus Sewa** expansion proposals, and ongoing route rationalization due to operating deficits.
- **Coordinates, full stage fare tables, and stop accessibility are unavailable:** No official stop list with verified `(latitude, longitude)`, stop IDs, or wheelchair boarding status is publicly downloadable.

---

## 2. Current Transport Authority & Operating Structure

| Entity | Role | Relationship / Notes | Official Channels |
|---|---|---|---|
| **Chhatrapati Sambhajinagar Municipal Corporation (CSMC)** | Municipal civic authority | Parent civic body overseeing urban governance, municipal bus policy, and conductor/fare oversight (`chhsambhajinagarmc.org`). | `https://chhsambhajinagarmc.org` |
| **Aurangabad Smart City Development Corporation Ltd. (ASCDCL)** | Smart Cities SPV & Smart Bus division | Manages Smart Bus ITMS (VTS, CCTV, digital displays, ETMs), depots (e.g., Jadhavwadi), and route planning under CSMC. | `https://aurangabadsmartcity.in` · Tel: `0240-2617101` · `admin@aurangabadsmartcity.in` · `ascdcl.aurangabad@gmail.com` · Office: War Room, Dr. Babasaheb Ambedkar Research Center, Near Aamkhas Maidan, 431001 |
| **Maharashtra State Road Transport Corporation (MSRTC)** | Launch joint-operations partner | Partnered with ASCDCL from January 2019 under a Public-Public Partnership (PPP) model for city bus operations. | State transport portal / Central Bus Stand counters |
| **Private E-Bus Operator (Evey Trans / Olectra)** | Electric bus fleet & driver operations | Operates newer 9-meter AC e-buses (initial ~34–35 units flagged off) from Jadhavwadi depot while CSMC/Smart City manages conductors and ticketing. | Managed via CSMC / ASCDCL contracts |

### Machine-Readable Feed & Tracking API Status
- **Official GTFS (static):** **Unavailable** publicly.
- **Official GTFS-RT / Public VTS API:** **Unavailable** publicly. Live GPS tracking exists internally via ITMS/VTS and is surfaced only inside consumer mobile apps (**Mazi Smart Bus** / **Chalo App**).

---

## 3. Data Source Register

Classification categories:
1. `Official published` · 2. `Independently corroborated` · 3. `Historical` · 4. `Unverified` · 5. `Unavailable`

| ID | Source Name | URL / Channel | Source Type | Published / Era | Retrieved | Information Supported | Reliability & Verification Status | Conflicts / Notes |
|---|---|---|---|---|---|---|---|---|
| `SRC-01` | ASCDCL Smart City Portal — Smart Bus & Contact | `https://aurangabadsmartcity.in/` | `official_agency` | ~2019–2023 (static portal pages) | 2026-12-30 | Authority structure, ASCDCL–MSRTC PPP, ~100 buses / ~27 routes overview, sample Route 1 timings, ETM/pass overview, office contact | **Official published** (`historical` for static route/fleet counts) | Static website counts conflict with newer 2025–2026 e-bus induction and deficit/rationalization news |
| `SRC-02` | CSMC Official Municipal Portal | `https://chhsambhajinagarmc.org/` | `official_agency` | Active | 2026-12-30 | Municipal governance, `admin@aurangabadsmartcity.in` contact reference, *Saksham* disability welfare initiative | **Official published** (`verified` for authority/contact) | Does not host downloadable transit GTFS or route CSVs |
| `SRC-03` | News Coverage — AC E-Bus Launch & Jadhavwadi Depot (Times of India, Sakal, Swarajya, Lokmat, Maharashtra Times, Loksatta) | `timesofindia.com`, `esakal.com`, `swarajyamag.com`, `lokmat.com`, `maharashtratimes.com`, `loksatta.com` | `news_report` | 2024–2026 | 2026-12-30 | Induction of 34–35 AC e-buses (Olectra/Evey Trans), Jadhavwadi depot, CSMC conductor/private driver split, PM-eBus 100+ proposal, ~20% fare revision, operating deficit/rationalization | **Independently corroborated** (`unverified` for exact route-level tables) | Demonstrates that 2019–2022 static fleet/route counts are outdated |
| `SRC-04` | Archived Smart City Bus Timetable PDFs (Scribd mirrors) | `scribd.com` (user-uploaded timetable PDFs) | `third_party_archive` | Historical (launch era) | 2026-12-30 | Legacy route numbers, stop names, departure tables | **Historical / Unverified** | Third-party mirror; cannot be treated as active 2026 schedules without CSMC/ASCDCL sign-off |
| `SRC-05` | State / MSRTC Concession Guidelines (News & Info Portals) | `livemint.com`, `sttimetable.com`, `indiatimes.com` | `news_report` / `secondary` | 2023–2025 | 2026-12-30 | Senior citizen concessions (65–75: 50%; 75+: free *Amrut Jyeshtha Nagrik Yojana*), student pass ~66.6% subsidy, *Punyashlok Ahilyabai Holkar Yojana*, *divyang* UDID policy | **Independently corroborated** for state MSRTC norms (`unverified` for municipal e-bus parity) | Municipal city-bus vs. state MSRTC concession applicability differs across pass types |
| `SRC-06` | Mazi Smart Bus / Chalo Mobile App Listings | `softonic.com`, `lokmat.com`, `lokmattimes.com` | `app_ecosystem` | ~2020–2024 | 2026-12-30 | Presence of live GPS ETA & digital ticketing inside proprietary mobile apps | **Independently corroborated** (`unavailable` as open API) | No public developer API or GTFS export |
| `SRC-07` | Official Open GTFS / Stop Coordinate Dataset | N/A | `open_data` | N/A | 2026-12-30 | Machine-readable stops, coordinates, sequences, shapes | **Unavailable** | No official feed located |

---

## 4. Route Information

- **What is known:**
  - ASCDCL's portal historically lists roughly **27 main city bus routes** operated under the ASCDCL–MSRTC partnership.
  - Sample published corridor from `SRC-01`: **Route No. 1 (Railway Station ↔ Shahgunj)**.
- **What is NOT verified:**
  - Complete, currently active route list after the 2025–2026 e-bus rollout and municipal route rationalization.
  - Exact `direction`, `origin_stop_id`, `destination_stop_id`, and ordered `transit_route_stops` sequences for all active corridors.
- **Audit rule:** Historical 2019–2022 route lists are marked `outdated` / `unverified` and **not** imported into `transit_routes`.

---

## 5. Stop Information

- **Official stop list:** Not published as a structured CSV/GeoJSON/GTFS `stops.txt`.
- **Coordinates & identifiers:** No verified `latitude`, `longitude`, or `external_id` dataset is available from CSMC/ASCDCL.
- **Alternate spellings:** City name transition (*Aurangabad* ↔ *Chhatrapati Sambhajinagar*) and Marathi/English transliteration variants exist across portals.
- **Audit rule:** Any future stop imported without surveyed/official coordinates must retain `latitude = NULL` and `longitude = NULL`.

---

## 6. Schedule Information

- **Sample historical timing (`SRC-01`, Route No. 1):**
  - *Railway Station → Shahgunj:* First bus `08:20 AM`, Last bus `08:00 PM`, Frequency `~30 min`.
  - *Shahgunj → Railway Station:* First bus `08:50 AM`, Last bus `07:30 PM`, Frequency `~30 min`.
- **Gaps:** Operating-day masks, seasonal/holiday schedules, and current 2026 e-bus departure schedules are **unavailable** from authoritative machine-readable sources.

---

## 7. Fare Information

- **General fares:**
  - Historically started at ~₹5 minimum stage up to ₹40+ for longer routes (`SRC-01` / news).
  - Subsequent ~20% fare revision reported in local press (`SRC-03`).
  - Android ETM machines issue tickets onboard; daily, weekly, monthly, and quarterly pass tiers exist (`SRC-01`).
- **Concessions:**
  - **Students:** Monthly pass subsidies (~66.6% under state norms) and free passes for girl students up to Class 12 (*Punyashlok Ahilyabai Holkar Yojana*), coordinated via educational institutions.
  - **Senior citizens:** 50% (ages 65–75) and 100% free (75+ under *Amrut Jyeshtha Nagrik Yojana*) on MSRTC state services with valid ID.
  - **Persons with disabilities (*Divyang*):** Extended under city bus policy at launch; requires UDID / government disability certificate.
- **Conflicts & gaps:** Exact current stage-wise `adult_fare` and `child_fare` INR tables for 2026 municipal + e-bus routes are **unavailable**.

---

## 8. Accessibility Information

- **Fare policy:** *Divyang* fare concessions are documented in policy announcements (`SRC-01` / `indiatimes.com`), and CSMC operates *Saksham* for local disability welfare registration (`SRC-02`).
- **Physical accessibility:** News reports note commuter concerns regarding bus floor heights and boarding ramps (`SRC-05`). No per-stop `wheelchair_boarding_status` (`accessible` / `inaccessible`), tactile paving, or low-floor vehicle assignment dataset exists—all stops remain **`unknown`**.

---

## 9. Conflicting Records

1. **Fleet size & route count:** `SRC-01` states ~100 smart buses across ~27 routes (MSRTC PPP), whereas `SRC-03` (2024–2026) documents a newer 34–35 AC e-bus rollout (Olectra/Evey Trans from Jadhavwadi depot), 100+ PM-eBus proposals, and route rationalization due to operational deficits.
2. **Operating app branding:** Both **Mazi Smart Bus** (ASCDCL) and **Chalo App** integration appear across municipal/news sources.
3. **Fare baseline:** Historical ₹5–₹40+ stage mentions conflict with later ~20% fare hike reports; no single current official fare chart is published online.
4. **Concession scope:** State MSRTC schemes (e.g., 75+ free travel) are well-documented on MSRTC services, whereas exact parity on newer municipal e-bus contracts is unconfirmed.

---

## 10. Missing Information

- Official machine-readable GTFS (`stops.txt`, `routes.txt`, `trips.txt`, `stop_times.txt`, `fare_rules.txt`).
- Verified stop `(latitude, longitude)` coordinates and unique stop IDs.
- Current 2026 active route list, ordered stop sequences, and e-bus vs. standard bus allocations.
- Current distance-stage fare chart (`adult_fare`, `child_fare`, `effective_from`).
- Verified per-stop `wheelchair_boarding_status`, step-free curb ramps, and bus shelter accessibility.

---

## 11. Data Freshness Assessment

| Dataset Area | Current Freshness | Assessment |
|---|---|---|
| Authority & Contact (`ASCDCL` / `CSMC`) | Current | Usable as `verified` agency metadata |
| E-Bus & PM-eBus Fleet Context | 2024–2026 | Current context, but route-level tables missing |
| Static Route List & Timetables (`SRC-01` / `SRC-04`) | Historical (2019–2022) | `outdated` / `unverified` — do not treat as active 2026 schedules |
| Stop Coordinates & Accessibility | N/A | `unavailable` |

---

## 12. Recommendations for Obtaining Authoritative Datasets

1. **Direct institutional request / RTI to CSMC & ASCDCL:** Request the current active route master list, stop list with depot/GIS coordinates, current stage-based fare notification, and e-bus timetable from `admin@aurangabadsmartcity.in` / ASCDCL Smart Bus War Room (`0240-2617101`).
2. **Request GTFS or CSV export from ITMS vendor:** Ask whether the existing VTS/ETM system (or Chalo/ASCDCL backend) can export static GTFS (`stops.txt`, `routes.txt`, `stop_times.txt`) for civic open-data use.
3. **Structured field survey for accessibility:** Conduct a GPS + accessibility audit at major hubs (e.g., Central Bus Stand, Railway Station, Kranti Chowk, CIDCO, Shahgunj) recording `wheelchair_boarding_status`, ramps, seating, and tactile paving with `last_verified_at` timestamps.
4. **Use the schema-aligned CSV templates** in `backend/data/transport/templates/` only after data is verified and linked to a `transport_data_sources` record.
