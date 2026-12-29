# GreenCircle Technical Architecture

## Modular Monolith Design

GreenCircle uses a **modular monolithic architecture** tailored for a 2-member hackathon team—easy to build, test, integrate, and deploy on **Vercel** (frontend) + **Render** (backend) + **PostgreSQL**.

```text
React + Vite + Tailwind CSS (Recharts + Leaflet/OpenStreetMap)
   │   10 screens · shared sidebar layout for screens 3–10
   ▼   HTTPS / REST API (/api/v1)
FastAPI Backend (JWT Auth · Per-Community RBAC · Pydantic Validation)
   ├── carbon_engine.py          Emission calculations, factor snapshots, hotspots, history
   ├── recommendation_engine.py  Hybrid rules + S = 0.4I + 0.3F + 0.2P + 0.1C scoring
   ├── carpool_engine.py         Smart hub/time matching + two-way trip confirmation
   ├── campaign_engine.py        Events, attendance, verified leaderboard
   └── impact_engine.py          Baseline vs current vs avoided CO2e + scenario calculator
   ▼   SQLAlchemy 2.0 ORM
PostgreSQL Database (with zero-config SQLite fallback for local prototype testing)
```

## Multi-Community Isolation

All community-scoped records include `community_id`. Permissions are checked **per membership** via `require_membership()` and `require_admin()` in `backend/app/core/deps.py`.

Both `COLLEGE` and `RESIDENTIAL` communities run on the exact same schema, APIs, and UI without maintaining separate codebases.

## Core Story vs Supporting Features

- **Core Innovation**: Measure → Identify → Recommend → Act → Verify → Reduce (transport, electricity, water, waste carbon footprint, hotspots, hybrid AI ranking, carpooling, verified avoided CO₂e).
- **Supporting Extensions**: Heat/heavy-rain advisories (simulated demo feed), reward coupons linked to verified points, and a deterministic future-impact scenario calculator.
