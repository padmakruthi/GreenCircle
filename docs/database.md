# GreenCircle Database Schema

## 11 Core Tables

| # | Table | Purpose |
|---|-------|---------|
| 1 | `users` | Account credentials (`password_hash` via bcrypt), unique `email` |
| 2 | `communities` | `COLLEGE` or `RESIDENTIAL`, unique `invite_code` |
| 3 | `memberships` | Per-community RBAC (`ADMIN`/`MEMBER`), `PENDING`/`ACTIVE`, `eco_points`, ride-sharing consent |
| 4 | `activities` | Transport, electricity, water, waste logs with **snapshotted** `emission_factor`, `factor_source`, `factor_version` |
| 5 | `recommendations` | Hybrid AI suggestions with `impact_score`, `feasibility_score`, `participation_score`, `confidence_score`, `priority_score` |
| 6 | `actions` | Implementation tracker (`PLANNED` → `COMPLETED` → `VERIFIED`) with admin verification audit |
| 7 | `rides` | Hub-level carpool offers (no exact home addresses) + `driver_confirmed` for two-way verification |
| 8 | `ride_requests` | Seat requests (`PENDING`/`ACCEPTED`/`REJECTED`) + `passenger_confirmed` for two-way verification |
| 9 | `events` | Campaigns (`NO_VEHICLE_DAY`, `MARATHON`, `PLANTATION`, `ENERGY_AUDIT`, `WORKSHOP`) |
| 10 | `event_participants` | Unique `(event_id, user_id)` registrations and verified attendance |
| 11 | `impact_records` | Community baseline, current, avoided CO₂e with `methodology_version` |

## Additional Reference & Supporting Tables

- `carbon_factors`: Published emission-factor catalog (`GC-EF-2026.1`) with unique `(category, subtype, version)`.
- `reward_coupons` & `coupon_redemptions`: Supporting engagement feature unlocked by verified eco points.
- `weather_alerts`: Supporting resilience feature for heat and heavy-rain commute advisories (clearly tagged as simulated demo feed).
