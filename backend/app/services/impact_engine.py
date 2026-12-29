from datetime import date, datetime, timezone
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.models.entities import (
    Action,
    ActionStatus,
    Activity,
    Community,
    Event,
    EventParticipant,
    ImpactRecord,
    Membership,
    MembershipStatus,
    Recommendation,
    Ride,
)
from app.services.carbon_engine import (
    get_avoided_breakdown,
    get_carbon_history,
    get_community_carbon_summary,
    get_emission_hotspots,
)


def refresh_impact_records(db: Session, community_id: str) -> List[ImpactRecord]:
    hotspots = get_emission_hotspots(db, community_id)
    avoided = get_avoided_breakdown(db, community_id)
    today = date.today()
    month_start = today.replace(day=1)

    # Clear current-period snapshot and write transparent fresh records
    db.query(ImpactRecord).filter(
        ImpactRecord.community_id == community_id,
        ImpactRecord.period_start == month_start,
    ).delete(synchronize_session=False)

    records: List[ImpactRecord] = []
    for row in hotspots["categories"]:
        cat = row["category"]
        cat_avoided = 0.0
        if cat == "TRANSPORT":
            cat_avoided += avoided["verified_carpool_kg"] + avoided["verified_events_kg"] * 0.6
        elif cat == "ELECTRICITY":
            cat_avoided += avoided["verified_actions_kg"] * 0.45
        elif cat == "WASTE":
            cat_avoided += avoided["verified_actions_kg"] * 0.25 + avoided["verified_events_kg"] * 0.2
        elif cat == "WATER":
            cat_avoided += avoided["verified_events_kg"] * 0.2

        # Add action avoided specifically matched by recommendation category
        rec = ImpactRecord(
            community_id=community_id,
            category=cat,
            baseline_kg=row["baseline_kg"],
            current_kg=row["current_kg"],
            avoided_kg=round(cat_avoided, 2),
            period_start=month_start,
            period_end=today,
            methodology_version="GC-METHOD-v1.0",
        )
        db.add(rec)
        records.append(rec)

    db.commit()
    return records


def get_community_impact(db: Session, community_id: str) -> Dict[str, Any]:
    summary = get_community_carbon_summary(db, community_id)
    hotspots = get_emission_hotspots(db, community_id)
    recs = db.query(Recommendation).filter(Recommendation.community_id == community_id).all()
    actions = db.query(Action).filter(Action.community_id == community_id).all()
    verified_actions = [a for a in actions if a.action_status == ActionStatus.VERIFIED]
    planned_or_completed = [a for a in actions if a.action_status != ActionStatus.VERIFIED]

    potential_saving_kg = round(sum(r.estimated_saving_kg for r in recs if r.status.value != "DISMISSED"), 2)
    verified_rides = (
        db.query(Ride)
        .filter(Ride.community_id == community_id, Ride.points_awarded.is_(True))
        .count()
    )
    attended_events = (
        db.query(EventParticipant)
        .join(Event, Event.id == EventParticipant.event_id)
        .filter(Event.community_id == community_id, EventParticipant.participation_status == "ATTENDED")
        .count()
    )
    active_members = (
        db.query(Membership)
        .filter(Membership.community_id == community_id, Membership.status == MembershipStatus.ACTIVE)
        .count()
    )

    return {
        "community_id": community_id,
        "baseline_kg": summary["baseline_emissions_kg"],
        "current_kg": summary["total_emissions_kg"],
        "net_delta_kg": summary["net_delta_vs_baseline_kg"],
        "reduction_percent": summary["reduction_percent_vs_baseline"],
        "verified_avoided_kg": summary["avoided_emissions_kg"],
        "avoided_breakdown": summary["avoided_breakdown"],
        "estimated_potential_saving_kg": potential_saving_kg,
        "verified_actions_count": len(verified_actions),
        "pending_actions_count": len(planned_or_completed),
        "verified_carpool_trips": verified_rides,
        "verified_event_attendances": attended_events,
        "active_members": active_members,
        "categories": hotspots["categories"],
        "methodology_version": "GC-METHOD-v1.0",
        "factor_version": "GC-EF-2026.1",
        "transparency_note": (
            "Avoided CO₂e combines verified actions, two-way confirmed carpool trips, and attended campaigns. "
            "Potential savings are scenario estimates, not guaranteed reductions."
        ),
    }


def get_monthly_impact(db: Session, community_id: str) -> Dict[str, Any]:
    history = get_carbon_history(db, community_id)
    summary = get_community_carbon_summary(db, community_id)
    monthly = history["monthly"]

    # Attach transparent baseline comparison line per month
    base_avg = 0.0
    baseline_months = [m["baseline_kg"] for m in monthly if m["baseline_kg"] > 0]
    if baseline_months:
        base_avg = round(sum(baseline_months) / len(baseline_months), 2)

    enriched = []
    for m in monthly:
        baseline_ref = m["baseline_kg"] if m["baseline_kg"] > 0 else base_avg
        current = m["current_kg"]
        estimated_diff = round(baseline_ref - current, 2) if baseline_ref > 0 and current > 0 else 0.0
        enriched.append(
            {
                **m,
                "baseline_reference_kg": baseline_ref,
                "estimated_reduction_kg": max(0.0, estimated_diff),
            }
        )

    return {
        "community_id": community_id,
        "monthly": enriched,
        "verified_avoided_total_kg": summary["avoided_emissions_kg"],
        "methodology_version": "GC-METHOD-v1.0",
    }


def calculate_future_scenario(
    db: Session,
    community_id: str,
    carpool_adoption_pct: float = 30.0,
    electricity_cut_pct: float = 15.0,
    waste_compost_pct: float = 50.0,
    water_cut_pct: float = 10.0,
) -> Dict[str, Any]:
    """
    Future Impact Estimate (Scenario Calculator — improved feature).
    Transparently estimates possible CO2e savings if suggestions are followed.
    Explicitly labeled as a deterministic scenario estimate, NOT a trained ML prediction.
    """
    hotspots = get_emission_hotspots(db, community_id)
    cat_map = {c["category"]: c["current_kg"] for c in hotspots["categories"]}

    t_save = round(cat_map.get("TRANSPORT", 0.0) * (max(0.0, min(100.0, carpool_adoption_pct)) / 100.0) * 0.5, 2)
    e_save = round(cat_map.get("ELECTRICITY", 0.0) * (max(0.0, min(100.0, electricity_cut_pct)) / 100.0), 2)
    wa_save = round(cat_map.get("WASTE", 0.0) * (max(0.0, min(100.0, waste_compost_pct)) / 100.0) * 0.85, 2)
    wt_save = round(cat_map.get("WATER", 0.0) * (max(0.0, min(100.0, water_cut_pct)) / 100.0), 2)

    current_total = hotspots["total_current_kg"]
    projected_saving = round(t_save + e_save + wa_save + wt_save, 2)
    projected_footprint = round(max(0.0, current_total - projected_saving), 2)
    projected_pct = round((projected_saving / current_total) * 100, 1) if current_total > 0 else 0.0

    # Simple intuitive equivalence (approx 21 kg CO2/year per mature tree absorption reference)
    tree_equiv_year = round((projected_saving * 12) / 21.0, 1) if projected_saving > 0 else 0.0

    return {
        "community_id": community_id,
        "type": "DETERMINISTIC_SCENARIO_ESTIMATE",
        "disclaimer": (
            "This is a transparent what-if scenario estimate based on your current logged emissions "
            "and documented factors — not a trained ML forecast."
        ),
        "assumptions": {
            "carpool_adoption_pct": carpool_adoption_pct,
            "electricity_cut_pct": electricity_cut_pct,
            "waste_compost_pct": waste_compost_pct,
            "water_cut_pct": water_cut_pct,
        },
        "current_total_kg": current_total,
        "projected_saving_kg": projected_saving,
        "projected_footprint_kg": projected_footprint,
        "projected_reduction_percent": projected_pct,
        "category_savings_kg": {
            "TRANSPORT": t_save,
            "ELECTRICITY": e_save,
            "WASTE": wa_save,
            "WATER": wt_save,
        },
        "annualized_saving_kg": round(projected_saving * 12, 1),
        "illustrative_tree_years": tree_equiv_year,
    }


def generate_impact_report(db: Session, community_id: str) -> Dict[str, Any]:
    community = db.query(Community).filter(Community.id == community_id).first()
    if not community:
        raise ValueError("Community not found")
    impact = get_community_impact(db, community_id)
    monthly = get_monthly_impact(db, community_id)
    activities_count = db.query(Activity).filter(Activity.community_id == community_id).count()

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "community": {
            "id": community.id,
            "name": community.name,
            "type": community.community_type.value,
            "location": community.location,
            "is_demo_data": community.is_demo_data,
        },
        "summary": impact,
        "monthly_trend": monthly["monthly"],
        "total_activity_records": activities_count,
        "methodology": {
            "version": "GC-METHOD-v1.0",
            "factor_version": "GC-EF-2026.1",
            "sources": [
                "CEA CO2 Baseline Database v19 (India Grid Electricity)",
                "UK DESNZ/DEFRA 2024 Greenhouse Gas Conversion Factors",
                "IPCC / EPA Municipal Waste & Composting Estimates",
            ],
            "audit_rule": "Emission factor values are snapshotted per activity record; historical entries are never silently recalculated.",
        },
    }
