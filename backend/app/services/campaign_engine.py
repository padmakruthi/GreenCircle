from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.models.entities import (
    Action,
    ActionStatus,
    Event,
    EventParticipant,
    Membership,
    MembershipStatus,
    Ride,
    User,
)


def get_community_leaderboard(db: Session, community_id: str) -> List[Dict[str, Any]]:
    members = (
        db.query(Membership, User)
        .join(User, User.id == Membership.user_id)
        .filter(Membership.community_id == community_id, Membership.status == MembershipStatus.ACTIVE)
        .all()
    )

    actions = (
        db.query(Action)
        .filter(Action.community_id == community_id, Action.action_status == ActionStatus.VERIFIED)
        .all()
    )
    events_attended = (
        db.query(EventParticipant)
        .join(Event, Event.id == EventParticipant.event_id)
        .filter(Event.community_id == community_id, EventParticipant.participation_status == "ATTENDED")
        .all()
    )
    rides_done = (
        db.query(Ride)
        .filter(Ride.community_id == community_id, Ride.points_awarded.is_(True))
        .all()
    )

    actions_by_user: Dict[str, int] = {}
    saved_by_user: Dict[str, float] = {}
    for a in actions:
        actions_by_user[a.user_id] = actions_by_user.get(a.user_id, 0) + 1
        saved_by_user[a.user_id] = saved_by_user.get(a.user_id, 0.0) + a.verified_saving_kg

    events_by_user: Dict[str, int] = {}
    for ep in events_attended:
        events_by_user[ep.user_id] = events_by_user.get(ep.user_id, 0) + 1
        saved_by_user[ep.user_id] = saved_by_user.get(ep.user_id, 0.0) + ep.avoided_co2_kg

    rides_by_user: Dict[str, int] = {}
    for r in rides_done:
        rides_by_user[r.driver_id] = rides_by_user.get(r.driver_id, 0) + 1
        saved_by_user[r.driver_id] = saved_by_user.get(r.driver_id, 0.0) + r.avoided_co2_kg

    rows = []
    for mem, user in members:
        rows.append(
            {
                "user_id": user.id,
                "name": user.name,
                "role": mem.role.value,
                "verified_points": mem.eco_points,
                "verified_actions": actions_by_user.get(user.id, 0),
                "events_attended": events_by_user.get(user.id, 0),
                "verified_rides_hosted": rides_by_user.get(user.id, 0),
                "estimated_avoided_kg": round(saved_by_user.get(user.id, 0.0), 2),
                "rewards_eligible": mem.eco_points >= 100,
            }
        )

    rows.sort(key=lambda r: (r["verified_points"], r["verified_actions"]), reverse=True)
    for idx, row in enumerate(rows, start=1):
        row["rank"] = idx
    return rows
