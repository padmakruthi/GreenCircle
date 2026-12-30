<div align="center">

<!-- GrassBridge-Inspired GreenCircle Banner -->
<img src="https://img.shields.io/badge/GreenCircle-Carbon%20Action%20OS-032E1C?style=for-the-badge&labelColor=18AC76" alt="GreenCircle" />
<img src="https://img.shields.io/badge/Pilot-Hyderabad%20(Dundigal%20%26%20Gachibowli)-D7F4B5?style=for-the-badge&labelColor=032E1C" alt="Hyderabad Pilot" />
<img src="https://img.shields.io/badge/Stack-FastAPI%20%7C%20React%20%7C%20SQLAlchemy-171717?style=for-the-badge&labelColor=18AC76" alt="Stack" />
<img src="https://img.shields.io/badge/Tests-Pytest%20Passing-18AC76?style=for-the-badge&labelColor=032E1C" alt="Tests Passing" />

<br/><br/>

# GreenCircle

### One platform. Multiple communities. Measurable climate action.

> **GreenCircle doesn't stop at telling a community how much carbon it emits. It helps the community decide what to reduce, take action, and track the difference.**

**Core Workflow:** `Measure` → `Identify` → `Recommend` → `Act` → `Verify` → `Reduce`

[Live API & Docs](#-quick-start) · [Architecture](#-system-architecture) · [Hyderabad Pilot](#-hyderabad-dual-pilot-data) · [Team](#-team)

</div>

---

## Core Story & Innovation

Carbon-footprint **measurement and verified reduction**—not generic climate awareness or weather alerts—sit at the center of GreenCircle. The same codebase serves both **college campuses** (primary pilot) and **residential colonies** (secondary pilot) with complete per-community RBAC isolation.

```mermaid
flowchart LR
    A["01 · Measure<br/>Transport · Electricity<br/>Water · Waste"] --> B["02 · Identify<br/>Community Emission<br/>Hotspots"]
    B --> C["03 · Recommend<br/>Hybrid AI Ranking<br/>S = 0.4I+0.3F+0.2P+0.1C"]
    C --> D["04 · Act<br/>Smart Carpool &<br/>Campaigns"]
    D --> E["05 · Verify<br/>Two-Way Ride Confirm<br/>& Admin Review"]
    E --> F["06 · Reduce<br/>Baseline vs Current<br/>Avoided CO₂e"]
```

---

## Team

| Member | Department | Roll No | Role | Focus |
| --- | --- | --- | --- | --- |
| **B P S KRUTHI** | CSE | `24951A05E9` | Backend, AI & Product Engineering | FastAPI architecture, carbon & recommendation engines, carpool matching, database schema |
| **B NAVYA SRI** | CSE | `24951A05M7` | Frontend, UI/UX & Community Experience | Design system, dashboards, carpool map UX, campaigns, analytics & pitch presentation |

---

## Key Features

### Core Platform (P0 / P1)
- **Dual-Pilot Multi-Community Platform:** One schema, API, and UI power both **`COLLEGE`** and **`RESIDENTIAL`** communities scoped by `community_id`.
- **Per-Community Auth & RBAC:** `bcrypt`-hashed passwords, JWT authentication (`python-jose`), and separate `ADMIN` / `MEMBER` roles per membership.
- **Carbon Activity Assessment (4 Categories):** Live CO₂e preview for **Transport**, **Electricity**, **Water**, and **Waste** with **immutable emission-factor snapshots** (`GC-EF-2026.1`: DEFRA 2024, CEA India Grid v19, IPCC/EPA estimates) so historical logs are never silently rewritten.
- **Emission Hotspot Detection:** Ranks categories by share and delta against baseline (`TRANSPORT` `#1` in the College pilot; `ELECTRICITY` `#1` in the Residential pilot).
- **Hybrid AI Recommendation Engine:** Rules + explainable weighted scoring **`S = 0.4×Impact + 0.3×Feasibility + 0.2×Participation + 0.1×Confidence`** (prototype weights, 0–100) + **Ask AI Planner** prompt + interactive **4-step checklists with tick marks (`✓`)**.
- **Smart Carpool & Two-Way Confirmation:** Haversine distance + destination + departure window matching, privacy-safe hub landmarks (no exact home addresses), seat request approvals, and **two-way confirmation** (both driver and accepted rider must confirm before points & avoided CO₂e unlock).
- **Community Campaigns & Attendance:** Create and join *No-Vehicle Days*, *Green Marathons*, *Plantation Drives*, and *Energy Audits* with live participant chips.
- **Overall Admin Command Center:** Cross-community portfolio summary aggregating members, pending approvals, campaigns joined/attended, rides, and verified avoided CO₂e across all communities.
- **Impact Analytics & Scenario Estimator:** Baseline vs current comparison, monthly trend, downloadable JSON report, and a transparent **deterministic what-if scenario calculator** (explicitly labeled as an estimate, not ML).

### Design, Experience & Supporting Features
- **GrassBridge-Inspired Design System:** Deep Forest Green (`#032E1C`), Pale Lime (`#D7F4B5`), Fresh Emerald (`#18AC76`), Charcoal (`#171717`), dot-matrix canvas, **Light / Dark Mode toggle**, uniform inline **SVG icons**, and **smooth parallax motion**.
- **Animated Hyderabad Hub Map + Google Maps API Link:** Built-in offline vector map showing **Hussain Sagar Lake**, **Metro Blue/Red corridors**, **West ORR arc**, animated cars flowing from **Dundigal → every Hyderabad hub**, **`Detect My Location`** (`navigator.geolocation`), direct **`Google Maps ↗`** directions, and optional Google Maps Embed API key support.
- **Personal Carbon Meter:** Semi-circular gauge comparing personal tracked CO₂e against the community average across **LOW / MODERATE / HIGH** zones.
- **Voice Notifications (`SpeechSynthesis`):** Offline spoken briefings, toggleable header voice alerts, per-card audio playback, and admin alert broadcasts.
- **New Person Sign-Up Flow:** One-click registration + community join + personal Hyderabad hub selection right on the entry screen.
- **Supporting Extensions** *(clearly separated from core innovation)*: Simulated **Heat & Heavy-Rain Travel Advisories** and **Reward Coupons** (`GC-RWD-XXXXXX` vouchers redeemed with verified eco points).

---

## Hyderabad Dual-Pilot Data

All seeded pilot figures, weather advisories, and partner coupons are explicitly tagged as **simulated demo data**.

| Pilot Community | Type | Invite Code | `#1` Hotspot | Top AI Action |
| --- | --- | --- | --- | --- |
| **Greenfield Institute of Technology** *(Gachibowli, Hyderabad)* | `COLLEGE` | `GIT-CAMPUS` | `TRANSPORT` (`57.3%`) | *Launch a 7-Day Smart Carpool Challenge* |
| **Sunrise Residency Colony** *(Kondapur, Hyderabad)* | `RESIDENTIAL` | `SUNRISE-RES` | `ELECTRICITY` (`88.8%`) | *Launch a Common-Area LED & AC Setpoint Optimization Drive* |

**Live Dundigal Hub (`17.5546, 78.4193`) Routes:** Pre-seeded available carpools from **Dundigal** to **Gachibowli Campus Gate**, **Hitech City Metro**, **KPHB Metro**, **Ameerpet Metro**, **Secunderabad Jn**, **Mehdipatnam Pillar**, and **Sunrise Colony (Kondapur)**.

---

## System Architecture

```mermaid
flowchart TB
    UI["Web UI<br/>Live /app (Offline SVG + Parallax + Voice)<br/>& React + Vite + Tailwind + Leaflet (frontend/)"]
    API["FastAPI Modular Monolith (/api/v1)<br/>JWT Auth · Per-Community RBAC · Validation"]
    E1["carbon_engine.py<br/>Factors · Hotspots · History"]
    E2["recommendation_engine.py<br/>Hybrid AI · S=0.4I+0.3F+0.2P+0.1C"]
    E3["carpool_engine.py<br/>Matching · Two-Way Confirm"]
    E4["impact_engine.py & campaign_engine.py<br/>Baseline · Reports · Scenarios · Leaderboard"]
    DB[("PostgreSQL / SQLite<br/>11 Core Tables + Factors + Supporting")]

    UI -->|"HTTPS / REST"| API
    API --> E1 & E2 & E3 & E4
    E1 & E2 & E3 & E4 --> DB
```

### Project Structure

```text
GreenCircle/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point (/api/v1, /app, /docs, /health)
│   │   ├── database.py          # SQLAlchemy engine & PostgreSQL/SQLite config
│   │   ├── core/                # config.py, security.py (JWT/bcrypt), deps.py (RBAC)
│   │   ├── models/entities.py   # 11 core tables + carbon_factors + supporting tables
│   │   ├── schemas/schemas.py   # Pydantic contracts
│   │   ├── routers/             # auth, communities, carbon, recommendations, carpool, events, impact, supporting
│   │   ├── services/            # carbon, recommendation, carpool, impact, campaign, seed
│   │   └── static/index.html    # Live zero-dependency UI (GrassBridge theme + parallax + voice)
│   ├── tests/test_engines.py    # Formula & end-to-end API pytest suite
│   ├── requirements.txt
│   └── .env.example
├── frontend/                    # Complete 10-screen React + Vite + Tailwind + Recharts + Leaflet app
├── docs/                        # architecture.md · database.md · methodology.md
└── README.md
```

---

## Quick Start

### 1. Run Backend + Live Web App (Instant Zero-npm Setup)

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- **Live Web App:** `http://127.0.0.1:8000/app`
- **Swagger API Docs:** `http://127.0.0.1:8000/docs`
- **Health Check:** `http://127.0.0.1:8000/health`

### 2. Run React + Vite Frontend (`frontend/`)

```powershell
cd frontend
npm install
npm run dev
```

- Open `http://localhost:5173` (requires npm registry access)

### 3. Run Automated Tests

```powershell
python -m pytest backend/tests/test_engines.py -v
```

---

## Demo Accounts

Password for all seeded accounts: `GreenCircle123!`

| Role | Email | Default Hub | Communities |
| --- | --- | --- | --- |
| **Admin** (`Dr. Ananya Rao`) | `admin@greencircle.edu` | Dundigal Hub | College + Residential |
| **Student** (`Aarav Sharma`) | `aarav@greencircle.edu` | Dundigal Hub | College + Residential *(has pending EV two-way ride confirm!)* |
| **Student** (`Priya Nair`) | `priya@greencircle.edu` | KPHB Metro Hub | College |
| **Resident** (`Meera Iyer`) | `meera@greencircle.edu` | Kondapur Colony | Residential |

Or click **`+ New Person`** on the login screen to register a fresh account live.

---

## Documentation

- [Architecture Guide](docs/architecture.md)
- [Database Schema (11 Core Tables + Supporting)](docs/database.md)
- [Carbon & AI Methodology](docs/methodology.md)

<div align="center">
  <sub>Built with purpose by <strong>B P S KRUTHI</strong> (CSE · <code>24951A05E9</code>) & <strong>B NAVYA SRI</strong> (CSE · <code>24951A05M7</code>) · GreenCircle — Awareness becomes action. Action becomes measurable impact.</sub>
</div>
