from collections import defaultdict
from datetime import date
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models.entities import (
    Action,
    ActionStatus,
    Activity,
    ActivityCategory,
    CarbonFactor,
    EventParticipant,
    Ride,
)

# Documented prototype emission factors (India / Global reference estimates).
# Clearly labeled with source & version so calculations are auditable and never silently rewritten.
DEFAULT_CARBON_FACTORS: List[Dict[str, Any]] = [
    # TRANSPORT (kg CO2e per km)
    {
        "category": ActivityCategory.TRANSPORT,
        "subtype": "petrol_car",
        "label": "Petrol Car (Solo)",
        "unit": "km",
        "factor_kg_per_unit": 0.171,
        "source": "UK DESNZ/DEFRA 2024 Avg Petrol Car",
        "version": "GC-EF-2026.1",
        "notes": "Assumes average occupancy of 1 person.",
    },
    {
        "category": ActivityCategory.TRANSPORT,
        "subtype": "diesel_car",
        "label": "Diesel Car (Solo)",
        "unit": "km",
        "factor_kg_per_unit": 0.168,
        "source": "UK DESNZ/DEFRA 2024 Avg Diesel Car",
        "version": "GC-EF-2026.1",
        "notes": "Tailpipe + average occupancy estimate.",
    },
    {
        "category": ActivityCategory.TRANSPORT,
        "subtype": "two_wheeler",
        "label": "Petrol Two-Wheeler / Scooter",
        "unit": "km",
        "factor_kg_per_unit": 0.083,
        "source": "India GHG Program / DEFRA Motorbike Avg",
        "version": "GC-EF-2026.1",
        "notes": "Typical commuter motorcycle/scooter.",
    },
    {
        "category": ActivityCategory.TRANSPORT,
        "subtype": "bus",
        "label": "Public Bus",
        "unit": "km",
        "factor_kg_per_unit": 0.089,
        "source": "UK DESNZ/DEFRA 2024 Local Bus",
        "version": "GC-EF-2026.1",
        "notes": "Per passenger-km.",
    },
    {
        "category": ActivityCategory.TRANSPORT,
        "subtype": "metro",
        "label": "Metro / Rail",
        "unit": "km",
        "factor_kg_per_unit": 0.035,
        "source": "IPCC / Urban Rail Estimate",
        "version": "GC-EF-2026.1",
        "notes": "Per passenger-km.",
    },
    {
        "category": ActivityCategory.TRANSPORT,
        "subtype": "ev_car",
        "label": "Electric Vehicle (Grid Charged)",
        "unit": "km",
        "factor_kg_per_unit": 0.053,
        "source": "Derived from CEA India Grid Factor",
        "version": "GC-EF-2026.1",
        "notes": "Assumes ~0.075 kWh/km to 0.14 kWh/km avg mix.",
    },
    {
        "category": ActivityCategory.TRANSPORT,
        "subtype": "default",
        "label": "General Commute (Avg Car)",
        "unit": "km",
        "factor_kg_per_unit": 0.171,
        "source": "UK DESNZ/DEFRA 2024 Avg Petrol Car",
        "version": "GC-EF-2026.1",
        "notes": "Default transport factor.",
    },
    # ELECTRICITY (kg CO2e per kWh)
    {
        "category": ActivityCategory.ELECTRICITY,
        "subtype": "grid_india",
        "label": "Grid Electricity (India Avg)",
        "unit": "kWh",
        "factor_kg_per_unit": 0.716,
        "source": "CEA CO2 Baseline Database v19 (India Grid)",
        "version": "GC-EF-2026.1",
        "notes": "Combined margin average estimate.",
    },
    {
        "category": ActivityCategory.ELECTRICITY,
        "subtype": "solar_rooftop",
        "label": "Rooftop Solar (Lifecycle)",
        "unit": "kWh",
        "factor_kg_per_unit": 0.045,
        "source": "IPCC AR6 Lifecycle Median Solar PV",
        "version": "GC-EF-2026.1",
        "notes": "Operational emissions are zero; value reflects lifecycle.",
    },
    {
        "category": ActivityCategory.ELECTRICITY,
        "subtype": "default",
        "label": "Grid Electricity (Default)",
        "unit": "kWh",
        "factor_kg_per_unit": 0.716,
        "source": "CEA CO2 Baseline Database v19 (India Grid)",
        "version": "GC-EF-2026.1",
        "notes": "Default electricity factor.",
    },
    # WATER (kg CO2e per litre)
    {
        "category": ActivityCategory.WATER,
        "subtype": "municipal",
        "label": "Municipal Water Supply & Treatment",
        "unit": "litres",
        "factor_kg_per_unit": 0.000344,
        "source": "UK DESNZ/DEFRA 2024 Water Supply",
        "version": "GC-EF-2026.1",
        "notes": "Includes pumping & water treatment estimate.",
    },
    {
        "category": ActivityCategory.WATER,
        "subtype": "heated",
        "label": "Heated Water (Electric Geyser Est.)",
        "unit": "litres",
        "factor_kg_per_unit": 0.025,
        "source": "Prototype Thermal + Grid Estimate",
        "version": "GC-EF-2026.1",
        "notes": "Estimated assuming ~25C rise via electric heater.",
    },
    {
        "category": ActivityCategory.WATER,
        "subtype": "default",
        "label": "Municipal Water (Default)",
        "unit": "litres",
        "factor_kg_per_unit": 0.000344,
        "source": "UK DESNZ/DEFRA 2024 Water Supply",
        "version": "GC-EF-2026.1",
        "notes": "Default water factor.",
    },
    # WASTE (kg CO2e per kg)
    {
        "category": ActivityCategory.WASTE,
        "subtype": "landfill_mixed",
        "label": "Mixed Municipal Waste (Landfill)",
        "unit": "kg",
        "factor_kg_per_unit": 0.587,
        "source": "IPCC / EPA Mixed Landfill Estimate",
        "version": "GC-EF-2026.1",
        "notes": "Estimate including fugitive methane potential.",
    },
    {
        "category": ActivityCategory.WASTE,
        "subtype": "composted",
        "label": "Organic Waste (Composted)",
        "unit": "kg",
        "factor_kg_per_unit": 0.089,
        "source": "DEFRA 2024 Composting Estimate",
        "version": "GC-EF-2026.1",
        "notes": "Significantly lower methane vs landfill.",
    },
    {
        "category": ActivityCategory.WASTE,
        "subtype": "recycled",
        "label": "Segregated Recyclables",
        "unit": "kg",
        "factor_kg_per_unit": 0.021,
        "source": "DEFRA 2024 Recycling Processing Avg",
        "version": "GC-EF-2026.1",
        "notes": "Sorting & transport estimate.",
    },
    {
        "category": ActivityCategory.WASTE,
        "subtype": "default",
        "label": "Mixed Waste (Default)",
        "unit": "kg",
        "factor_kg_per_unit": 0.587,
        "source": "IPCC / EPA Mixed Landfill Estimate",
        "version": "GC-EF-2026.1",
        "notes": "Default waste factor.",
    },
]


def ensure_carbon_factors(db: Session) -> None:
    existing = {(f.category, f.subtype, f.version) for f in db.query(CarbonFactor).all()}
    added = False
    for row in DEFAULT_CARBON_FACTORS:
        key = (row["category"], row["subtype"], row["version"])
        if key not in existing:
            db.add(CarbonFactor(**row))
            added = True
    if added:
        db.commit()


def get_factor(db: Session, category: ActivityCategory, subtype: str) -> CarbonFactor:
    factor = (
        db.query(CarbonFactor)
        .filter(
            CarbonFactor.category == category,
            CarbonFactor.subtype == subtype,
            CarbonFactor.is_active.is_(True),
        )
        .first()
    )
    if not factor:
        factor = (
            db.query(CarbonFactor)
            .filter(
                CarbonFactor.category == category,
                CarbonFactor.subtype == "default",
                CarbonFactor.is_active.is_(True),
            )
            .first()
        )
    if not factor:
        raise ValueError(f"No emission factor configured for category={category}")
    return factor


def calculate_emissions(value: float, factor_kg_per_unit: float) -> float:
    return round(float(value) * float(factor_kg_per_unit), 4)


def get_avoided_breakdown(db: Session, community_id: str) -> Dict[str, float]:
    verified_action_avoided = sum(
        a.verified_saving_kg
        for a in db.query(Action)
        .filter(Action.community_id == community_id, Action.action_status == ActionStatus.VERIFIED)
        .all()
    )
    carpool_avoided = sum(
        r.avoided_co2_kg
        for r in db.query(Ride)
        .filter(Ride.community_id == community_id, Ride.points_awarded.is_(True))
        .all()
    )
    # Query event participants strictly scoped to this community
    from app.models.entities import Event

    event_avoided = (
        db.query(EventParticipant)
        .join(Event, Event.id == EventParticipant.event_id)
        .filter(Event.community_id == community_id, EventParticipant.participation_status == "ATTENDED")
        .all()
    )
    event_avoided_total = sum(ep.avoided_co2_kg for ep in event_avoided)

    total = verified_action_avoided + carpool_avoided + event_avoided_total
    return {
        "verified_actions_kg": round(verified_action_avoided, 2),
        "verified_carpool_kg": round(carpool_avoided, 2),
        "verified_events_kg": round(event_avoided_total, 2),
        "total_avoided_kg": round(total, 2),
    }


def get_community_carbon_summary(db: Session, community_id: str, user_id: Optional[str] = None) -> Dict[str, Any]:
    activities = db.query(Activity).filter(Activity.community_id == community_id).all()
    baseline_acts = [a for a in activities if a.is_baseline]
    current_acts = [a for a in activities if not a.is_baseline]

    baseline_total = round(sum(a.emissions_kg for a in baseline_acts), 2)
    current_total = round(sum(a.emissions_kg for a in current_acts), 2)
    my_total = round(
        sum(a.emissions_kg for a in current_acts if user_id and a.user_id == user_id), 2
    )

    hotspots = get_emission_hotspots(db, community_id)
    top_hotspot = hotspots["categories"][0] if hotspots["categories"] else None
    avoided = get_avoided_breakdown(db, community_id)

    estimated_count = sum(1 for a in activities if a.data_quality != "MEASURED")
    measured_count = sum(1 for a in activities if a.data_quality == "MEASURED")

    # Compare baseline vs current emissions directly
    net_delta_kg = round(baseline_total - current_total, 2) if baseline_total > 0 else 0.0
    reduction_pct = round((net_delta_kg / baseline_total) * 100, 1) if baseline_total > 0 else 0.0

    return {
        "community_id": community_id,
        "total_emissions_kg": current_total,
        "baseline_emissions_kg": baseline_total,
        "net_delta_vs_baseline_kg": net_delta_kg,
        "reduction_percent_vs_baseline": reduction_pct,
        "my_emissions_kg": my_total,
        "avoided_emissions_kg": avoided["total_avoided_kg"],
        "avoided_breakdown": avoided,
        "activity_count": len(current_acts),
        "baseline_activity_count": len(baseline_acts),
        "top_hotspot": top_hotspot,
        "data_quality": {
            "measured_records": measured_count,
            "estimated_or_simulated_records": estimated_count,
            "methodology_version": "GC-METHOD-v1.0",
            "factor_version": "GC-EF-2026.1",
        },
    }


def get_emission_hotspots(db: Session, community_id: str) -> Dict[str, Any]:
    activities = db.query(Activity).filter(Activity.community_id == community_id).all()
    baseline_by_cat: Dict[str, float] = defaultdict(float)
    current_by_cat: Dict[str, float] = defaultdict(float)
    count_by_cat: Dict[str, int] = defaultdict(int)

    for cat in ActivityCategory:
        baseline_by_cat[cat.value] = 0.0
        current_by_cat[cat.value] = 0.0

    for a in activities:
        key = a.category.value
        if a.is_baseline:
            baseline_by_cat[key] += a.emissions_kg
        else:
            current_by_cat[key] += a.emissions_kg
            count_by_cat[key] += 1

    total_current = sum(current_by_cat.values())
    rows = []
    for cat in ActivityCategory:
        key = cat.value
        curr = round(current_by_cat[key], 2)
        base = round(baseline_by_cat[key], 2)
        share = round((curr / total_current) * 100, 1) if total_current > 0 else 0.0
        delta = round(base - curr, 2) if base > 0 else 0.0
        rows.append(
            {
                "category": key,
                "current_kg": curr,
                "baseline_kg": base,
                "delta_kg": delta,
                "share_percent": share,
                "activity_count": count_by_cat[key],
            }
        )
    rows.sort(key=lambda r: r["current_kg"], reverse=True)
    return {
        "community_id": community_id,
        "total_current_kg": round(total_current, 2),
        "total_baseline_kg": round(sum(baseline_by_cat.values()), 2),
        "categories": rows,
        "largest_category": rows[0]["category"] if rows and rows[0]["current_kg"] > 0 else None,
    }


def get_carbon_history(db: Session, community_id: str) -> Dict[str, Any]:
    activities = (
        db.query(Activity)
        .filter(Activity.community_id == community_id)
        .order_by(Activity.activity_date.asc())
        .all()
    )
    monthly: Dict[str, Dict[str, float]] = defaultdict(
        lambda: {
            "month": "",
            "TRANSPORT": 0.0,
            "ELECTRICITY": 0.0,
            "WATER": 0.0,
            "WASTE": 0.0,
            "total_kg": 0.0,
            "baseline_kg": 0.0,
            "current_kg": 0.0,
        }
    )
    for a in activities:
        d: date = a.activity_date
        label = d.strftime("%Y-%m")
        bucket = monthly[label]
        bucket["month"] = label
        if a.is_baseline:
            bucket["baseline_kg"] += a.emissions_kg
        else:
            bucket["current_kg"] += a.emissions_kg
            bucket[a.category.value] += a.emissions_kg
            bucket["total_kg"] += a.emissions_kg

    series = []
    for key in sorted(monthly.keys()):
        b = monthly[key]
        series.append(
            {
                "month": b["month"],
                "TRANSPORT": round(b["TRANSPORT"], 2),
                "ELECTRICITY": round(b["ELECTRICITY"], 2),
                "WATER": round(b["WATER"], 2),
                "WASTE": round(b["WASTE"], 2),
                "total_kg": round(b["total_kg"], 2),
                "baseline_kg": round(b["baseline_kg"], 2),
                "current_kg": round(b["current_kg"], 2),
            }
        )
    return {"community_id": community_id, "monthly": series}
