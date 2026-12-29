# GreenCircle — Community Carbon Measurement & Action Platform

> **GreenCircle doesn't stop at telling a community how much carbon it emits. It helps the community decide what to reduce, take action, and track the difference.**

**Core Workflow:** `Measure → Identify → Recommend → Act → Verify → Reduce`

One platform. Multiple communities. Supports **both College Campuses** (primary pilot) and **Residential Colonies** (secondary pilot) without separate codebases.

---

## Tech Stack

- **Frontend**: React + Vite + Tailwind CSS + Recharts + Leaflet (OpenStreetMap)
- **Backend**: Python + FastAPI + SQLAlchemy 2.0 + JWT (`python-jose` + `bcrypt`)
- **Database**: PostgreSQL-compatible schema (zero-config SQLite fallback for instant local demo)
- **AI Engine**: Explainable hybrid rule + weighted prioritization engine (`S = 0.4I + 0.3F + 0.2P + 0.1C`)

---

## Project Structure

```text
GreenCircle/
├── frontend/          # React + Vite + Tailwind (10 screens)
├── backend/           # FastAPI modular monolith + 4 core engines + pytest suite
│   ├── app/
│   │   ├── core/      # Config, JWT security, per-community RBAC deps
│   │   ├── models/    # 11 core tables + carbon_factors + supporting features
│   │   ├── schemas/   # Pydantic request/response contracts
│   │   ├── routers/   # /api/v1 REST endpoints
│   │   └── services/  # carbon, recommendation, carpool, impact, campaign, seed
│   └── tests/         # Engine & end-to-end API tests
└── docs/              # architecture.md, database.md, methodology.md
```

---

## Quick Start (Local Development)

### 1. Run Backend (FastAPI)

```powershell
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`
- Auto-seeds rich, clearly labeled simulated dual-pilot data on first startup!

### 2. Run Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

- Open `http://localhost:5173`

### 3. Run Backend Tests

```powershell
python -m pytest backend/tests/test_engines.py -v
```

---

## Demo Pilot Credentials

Password for all demo accounts: `GreenCircle123!`

| Role | Email | Communities |
|------|-------|-------------|
| Admin | `admin@greencircle.edu` | Greenfield Institute (`COLLEGE`) + Sunrise Residency (`RESIDENTIAL`) |
| Student Member | `aarav@greencircle.edu` | Greenfield Institute + Sunrise Residency |
| Student Member | `priya@greencircle.edu` | Greenfield Institute |
| Resident Member | `meera@greencircle.edu` | Sunrise Residency |

Invite Codes: `GIT-CAMPUS` (College Pilot) · `SUNRISE-RES` (Residential Pilot)

---

## New & Improved Supporting Features

Clearly labeled separately from the core carbon-measurement innovation:

- **New — Heat & Heavy-Rain Alerts**: Weather-based travel advisories (simulated demo feed).
- **New — Reward Coupons**: Verified eco points unlock partner discounts.
- **New — Two-Way Ride Confirmation**: Driver and rider must both confirm a completed trip before points & avoided CO₂e are credited.
- **Improved — Smart Commute Matching**: Hub-distance + destination + departure time compatibility scoring (Leaflet + OpenStreetMap).
- **Improved — Future Impact Estimate**: Transparent deterministic what-if scenario calculator.
- **Improved — Verified Leaderboard**: Ranks members by verified points linked to rewards.
