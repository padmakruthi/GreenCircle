from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.models.entities import (
    Action,
    Community,
    CommunityType,
    Membership,
    MembershipStatus,
    Recommendation,
    RecommendationStatus,
    Ride,
    RideStatus,
)
from app.services.carbon_engine import get_emission_hotspots


def compute_priority_score(impact: float, feasibility: float, participation: float, confidence: float) -> float:
    """
    Hybrid prototype prioritization formula from blueprint:
        S = 0.4 * I + 0.3 * F + 0.2 * P + 0.1 * C
    All inputs normalized to 0-100. Explicitly labeled as prototype weights.
    """
    i = max(0.0, min(100.0, impact))
    f = max(0.0, min(100.0, feasibility))
    p = max(0.0, min(100.0, participation))
    c = max(0.0, min(100.0, confidence))
    return round(0.4 * i + 0.3 * f + 0.2 * p + 0.1 * c, 1)


def _clamp(v: float, lo: float = 15.0, hi: float = 98.0) -> float:
    return round(max(lo, min(hi, v)), 1)


def generate_recommendations(db: Session, community_id: str) -> List[Recommendation]:
    """
    Hybrid AI Recommendation Engine (no external LLM/LangChain dependency):
      1. Rules inspect community hotspots, community type, active members, and ride supply.
      2. Weighted formula S = 0.4I + 0.3F + 0.2P + 0.1C ranks feasible interventions.
      3. Explainable reasoning translates metrics into clear, actionable guidance.
    """
    community = db.query(Community).filter(Community.id == community_id).first()
    if not community:
        raise ValueError("Community not found")

    hotspots = get_emission_hotspots(db, community_id)
    cat_map: Dict[str, Dict[str, Any]] = {c["category"]: c for c in hotspots["categories"]}
    total_current = hotspots["total_current_kg"]

    active_members = (
        db.query(Membership)
        .filter(Membership.community_id == community_id, Membership.status == MembershipStatus.ACTIVE)
        .count()
    )
    open_rides = (
        db.query(Ride)
        .filter(Ride.community_id == community_id, Ride.status.in_([RideStatus.OPEN, RideStatus.FULL]))
        .count()
    )
    past_actions = db.query(Action).filter(Action.community_id == community_id).count()

    is_college = community.community_type == CommunityType.COLLEGE

    def share(cat: str) -> float:
        return float(cat_map.get(cat, {}).get("share_percent", 0.0))

    def current_kg(cat: str) -> float:
        return float(cat_map.get(cat, {}).get("current_kg", 0.0))

    def act_count(cat: str) -> int:
        return int(cat_map.get(cat, {}).get("activity_count", 0))

    # Build rule-based candidate interventions
    candidates: List[Dict[str, Any]] = []

    t_share, t_kg = share("TRANSPORT"), current_kg("TRANSPORT")
    candidates.append(
        {
            "category": "TRANSPORT",
            "title": "Launch a 7-Day Smart Carpool Challenge"
            if is_college
            else "Organize a Weekday Office-Commute Carpool Pool",
            "problem_statement": (
                f"Transport accounts for {t_share:.1f}% ({t_kg:.1f} kg CO₂e) of tracked community emissions"
                + (" — currently the largest emission hotspot." if hotspots["largest_category"] == "TRANSPORT" else ".")
            ),
            "description": (
                f"With {active_members} active members and {open_rides} ride offers already listed, "
                "coordinating recurring shared rides across matching hubs can displace solo petrol trips. "
                "Two-way ride confirmation ensures avoided CO₂e and eco points are only awarded for verified trips."
            ),
            "suggested_next_action": "Invite compatible commuters on the Smart Carpool tab to confirm recurring shared routes.",
            "impact_score": _clamp(35 + t_share * 1.15),
            "feasibility_score": _clamp(68 + min(22, open_rides * 6)),
            "participation_score": _clamp(55 + min(35, active_members * 5)),
            "confidence_score": _clamp(42 + min(52, act_count("TRANSPORT") * 7)),
            "estimated_saving_kg": round(max(18.0, t_kg * 0.28), 1),
        }
    )

    if is_college:
        candidates.append(
            {
                "category": "TRANSPORT",
                "title": "Host a Campus No-Vehicle Day",
                "problem_statement": (
                    f"Single-occupancy commuting generates {t_kg:.1f} kg CO₂e ({t_share:.1f}% share) across logged trips."
                ),
                "description": (
                    "A scheduled No-Vehicle Day encourages students and faculty to walk, cycle, take public transit, "
                    "or use verified shared shuttles. High visibility makes it a strong anchor campaign for reducing peak transport load."
                ),
                "suggested_next_action": "Create a No-Vehicle Day event under Community Campaigns and log verified attendance.",
                "impact_score": _clamp(30 + t_share * 0.95),
                "feasibility_score": 76.0,
                "participation_score": _clamp(60 + min(30, active_members * 4)),
                "confidence_score": _clamp(48 + min(40, act_count("TRANSPORT") * 5)),
                "estimated_saving_kg": round(max(15.0, t_kg * 0.18), 1),
            }
        )

    e_share, e_kg = share("ELECTRICITY"), current_kg("ELECTRICITY")
    candidates.append(
        {
            "category": "ELECTRICITY",
            "title": "Run a Peak-Hour Classroom & Lab Power-Down Drive"
            if is_college
            else "Launch a Common-Area LED & AC Setpoint Optimization Drive",
            "problem_statement": (
                f"Electricity contributes {e_share:.1f}% ({e_kg:.1f} kg CO₂e) of tracked community emissions"
                + (" — the #1 emission source." if hotspots["largest_category"] == "ELECTRICITY" else ".")
            ),
            "description": (
                "India grid electricity carries a high carbon factor (~0.716 kg CO₂e/kWh, CEA v19). "
                "Raising AC setpoints by 2°C and powering down idle rooms/appliances during off-peak hours delivers immediate, measurable savings."
            ),
            "suggested_next_action": "Assign energy volunteers to run a 2-week checklist audit and upload meter notes for verification.",
            "impact_score": _clamp(32 + e_share * 1.15),
            "feasibility_score": 82.0,
            "participation_score": _clamp(50 + min(30, active_members * 4)),
            "confidence_score": _clamp(45 + min(48, act_count("ELECTRICITY") * 8)),
            "estimated_saving_kg": round(max(12.0, e_kg * 0.16), 1),
        }
    )

    wa_share, wa_kg = share("WASTE"), current_kg("WASTE")
    candidates.append(
        {
            "category": "WASTE",
            "title": "Start Wet-Waste Segregation & On-Site Composting",
            "problem_statement": (
                f"Waste accounts for {wa_share:.1f}% ({wa_kg:.1f} kg CO₂e) of community emissions, driven by mixed landfill disposal."
            ),
            "description": (
                "Diverting organic waste from landfill (0.587 kg CO₂e/kg) to composting (0.089 kg CO₂e/kg) "
                "cuts estimated emissions per kg by ~85% while supporting campus/colony greenery."
            ),
            "suggested_next_action": "Set up clearly labeled wet/dry bins in canteens or blocks and log weekly diverted kg.",
            "impact_score": _clamp(25 + wa_share * 1.3),
            "feasibility_score": 74.0,
            "participation_score": _clamp(52 + min(28, active_members * 3.5)),
            "confidence_score": _clamp(40 + min(45, act_count("WASTE") * 9)),
            "estimated_saving_kg": round(max(8.0, wa_kg * 0.45), 1),
        }
    )

    wt_share, wt_kg = share("WATER"), current_kg("WATER")
    candidates.append(
        {
            "category": "WATER",
            "title": "Install Low-Flow Aerators & Solar Water Heating Check",
            "problem_statement": (
                f"Water usage accounts for {wt_share:.1f}% ({wt_kg:.1f} kg CO₂e) of tracked emissions."
            ),
            "description": (
                "While municipal pumping has lower direct CO₂e per litre than electricity or petrol, "
                "heated water and pumping losses scale quickly across hostels or residential towers."
            ),
            "suggested_next_action": "Audit shared washrooms and hostel blocks for leaks and log monthly water savings.",
            "impact_score": _clamp(20 + wt_share * 1.25),
            "feasibility_score": 80.0,
            "participation_score": _clamp(46 + min(24, active_members * 3)),
            "confidence_score": _clamp(38 + min(44, act_count("WATER") * 8)),
            "estimated_saving_kg": round(max(4.0, wt_kg * 0.22), 1),
        }
    )

    # Slight confidence bump when community already has verified/completed action history
    history_bonus = min(8.0, past_actions * 2.0)

    # Refresh only NEW recommendations so accepted/dismissed history is preserved
    db.query(Recommendation).filter(
        Recommendation.community_id == community_id,
        Recommendation.status == RecommendationStatus.NEW,
    ).delete(synchronize_session=False)

    created: List[Recommendation] = []
    existing_titles = {
        r.title
        for r in db.query(Recommendation)
        .filter(Recommendation.community_id == community_id)
        .all()
    }

    for cand in candidates:
        if cand["title"] in existing_titles:
            continue
        conf = _clamp(cand["confidence_score"] + history_bonus)
        p_score = compute_priority_score(
            cand["impact_score"],
            cand["feasibility_score"],
            cand["participation_score"],
            conf,
        )
        rec = Recommendation(
            community_id=community_id,
            category=cand["category"],
            title=cand["title"],
            problem_statement=cand["problem_statement"],
            description=cand["description"],
            suggested_next_action=cand["suggested_next_action"],
            impact_score=cand["impact_score"],
            feasibility_score=cand["feasibility_score"],
            participation_score=cand["participation_score"],
            confidence_score=conf,
            priority_score=p_score,
            estimated_saving_kg=cand["estimated_saving_kg"],
            status=RecommendationStatus.NEW,
        )
        db.add(rec)
        created.append(rec)

    db.commit()
    for r in created:
        db.refresh(r)

    return (
        db.query(Recommendation)
        .filter(Recommendation.community_id == community_id)
        .order_by(Recommendation.priority_score.desc())
        .all()
    )
