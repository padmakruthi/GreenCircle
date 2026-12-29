from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_admin, require_membership
from app.database import get_db
from app.models.entities import (
    Event,
    EventParticipant,
    EventStatus,
    Membership,
    User,
)
from app.schemas.schemas import EventAttendanceRequest, EventCreate, EventOut
from app.services.campaign_engine import get_community_leaderboard
from app.services.impact_engine import refresh_impact_records

router = APIRouter(tags=["Events & Campaigns"])


def _serialize_event(event: Event, user_id: str, db: Session) -> EventOut:
    rows = (
        db.query(EventParticipant, User.name)
        .join(User, User.id == EventParticipant.user_id)
        .filter(EventParticipant.event_id == event.id)
        .all()
    )
    user_status = None
    attended = 0
    participants = []
    for ep, name in rows:
        if ep.user_id == user_id:
            user_status = ep.participation_status
        if ep.participation_status == "ATTENDED":
            attended += 1
        participants.append(
            {
                "user_id": ep.user_id,
                "name": name,
                "participation_status": ep.participation_status,
                "points_awarded": ep.points_awarded,
                "avoided_co2_kg": ep.avoided_co2_kg,
            }
        )
    return EventOut(
        id=event.id,
        community_id=event.community_id,
        title=event.title,
        event_type=event.event_type,
        description=event.description,
        location=event.location,
        event_date=event.event_date,
        estimated_saving_kg_per_participant=event.estimated_saving_kg_per_participant,
        points_reward=event.points_reward,
        status=event.status,
        registered_count=len(rows),
        attended_count=attended,
        user_status=user_status,
        participants=participants,
        created_at=event.created_at,
    )


@router.post("/events", response_model=EventOut, status_code=status.HTTP_201_CREATED)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(payload.community_id, current_user, db)
    event = Event(
        community_id=payload.community_id,
        title=payload.title.strip(),
        event_type=payload.event_type.strip().upper(),
        description=payload.description.strip(),
        location=payload.location.strip(),
        event_date=payload.event_date,
        estimated_saving_kg_per_participant=payload.estimated_saving_kg_per_participant,
        points_reward=payload.points_reward,
        created_by=current_user.id,
        status=EventStatus.UPCOMING,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return _serialize_event(event, current_user.id, db)


@router.get("/events", response_model=List[EventOut])
def list_events(
    community_id: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    events = (
        db.query(Event)
        .filter(Event.community_id == community_id)
        .order_by(Event.event_date.asc())
        .all()
    )
    return [_serialize_event(ev, current_user.id, db) for ev in events]


@router.post("/events/{event_id}/register", response_model=EventOut)
def register_event(
    event_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    require_membership(event.community_id, current_user, db, require_active=True)

    existing = (
        db.query(EventParticipant)
        .filter(EventParticipant.event_id == event_id, EventParticipant.user_id == current_user.id)
        .first()
    )
    if not existing:
        ep = EventParticipant(
            event_id=event_id,
            user_id=current_user.id,
            participation_status="REGISTERED",
        )
        db.add(ep)
        db.commit()
    return _serialize_event(event, current_user.id, db)


@router.post("/events/{event_id}/attendance", response_model=EventOut)
def record_attendance(
    event_id: str,
    payload: EventAttendanceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    target_user_id = payload.user_id or current_user.id
    if target_user_id != current_user.id:
        require_admin(event.community_id, current_user, db)
    else:
        require_membership(event.community_id, current_user, db, require_active=True)

    ep = (
        db.query(EventParticipant)
        .filter(EventParticipant.event_id == event_id, EventParticipant.user_id == target_user_id)
        .first()
    )
    if not ep:
        ep = EventParticipant(
            event_id=event_id,
            user_id=target_user_id,
            participation_status="REGISTERED",
        )
        db.add(ep)
        db.flush()

    if ep.participation_status != "ATTENDED":
        ep.participation_status = "ATTENDED"
        ep.points_awarded = event.points_reward
        ep.avoided_co2_kg = event.estimated_saving_kg_per_participant
        mem = (
            db.query(Membership)
            .filter(Membership.community_id == event.community_id, Membership.user_id == target_user_id)
            .first()
        )
        if mem:
            mem.eco_points += event.points_reward
        db.commit()
        refresh_impact_records(db, event.community_id)

    return _serialize_event(event, current_user.id, db)


@router.get("/communities/{community_id}/leaderboard")
def leaderboard(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return {
        "community_id": community_id,
        "members": get_community_leaderboard(db, community_id),
    }
