from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_admin, require_membership
from app.database import get_db
from app.models.entities import (
    Action,
    ActionStatus,
    Membership,
    Recommendation,
    RecommendationStatus,
    User,
)
from app.schemas.schemas import (
    ActionCompleteRequest,
    ActionCreate,
    ActionOut,
    ActionVerifyRequest,
    RecommendationOut,
    RecommendationStatusUpdate,
)
from app.services.impact_engine import refresh_impact_records
from app.services.recommendation_engine import generate_recommendations

router = APIRouter(tags=["AI Recommendations & Actions"])


@router.post("/communities/{community_id}/recommendations/generate", response_model=List[RecommendationOut])
def generate_community_recommendations(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    try:
        return generate_recommendations(db, community_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/communities/{community_id}/recommendations", response_model=List[RecommendationOut])
def list_recommendations(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return (
        db.query(Recommendation)
        .filter(Recommendation.community_id == community_id)
        .order_by(Recommendation.priority_score.desc())
        .all()
    )


@router.patch("/recommendations/{recommendation_id}/status", response_model=RecommendationOut)
def update_recommendation_status(
    recommendation_id: str,
    payload: RecommendationStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(Recommendation).filter(Recommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    require_membership(rec.community_id, current_user, db, require_active=True)
    rec.status = payload.status
    db.commit()
    db.refresh(rec)
    return rec


@router.post(
    "/recommendations/{recommendation_id}/actions",
    response_model=ActionOut,
    status_code=status.HTTP_201_CREATED,
)
def start_action(
    recommendation_id: str,
    payload: ActionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rec = db.query(Recommendation).filter(Recommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found")
    require_membership(rec.community_id, current_user, db, require_active=True)

    rec.status = RecommendationStatus.ACCEPTED
    action = Action(
        recommendation_id=rec.id,
        user_id=current_user.id,
        community_id=rec.community_id,
        title=rec.title,
        action_status=ActionStatus.PLANNED,
        estimated_saving_kg=rec.estimated_saving_kg,
        evidence_note=payload.evidence_note.strip(),
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    return ActionOut(**{**action.__dict__, "user_name": current_user.name})


@router.get("/communities/{community_id}/actions", response_model=List[ActionOut])
def list_community_actions(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    rows = (
        db.query(Action, User.name)
        .join(User, User.id == Action.user_id)
        .filter(Action.community_id == community_id)
        .order_by(Action.created_at.desc())
        .all()
    )
    return [ActionOut(**{**a.__dict__, "user_name": name}) for a, name in rows]


@router.patch("/actions/{action_id}/complete", response_model=ActionOut)
def complete_action(
    action_id: str,
    payload: ActionCompleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    action = db.query(Action).filter(Action.id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    require_membership(action.community_id, current_user, db, require_active=True)
    if action.action_status == ActionStatus.VERIFIED:
        raise HTTPException(status_code=400, detail="Action is already verified")

    action.action_status = ActionStatus.COMPLETED
    action.completed_at = datetime.now(timezone.utc)
    if payload.evidence_note.strip():
        action.evidence_note = payload.evidence_note.strip()
    db.commit()
    db.refresh(action)
    owner = db.query(User).filter(User.id == action.user_id).first()
    return ActionOut(**{**action.__dict__, "user_name": owner.name if owner else ""})


@router.patch("/actions/{action_id}/verify", response_model=ActionOut)
def verify_action(
    action_id: str,
    payload: ActionVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    action = db.query(Action).filter(Action.id == action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Action not found")
    require_admin(action.community_id, current_user, db)
    if action.action_status == ActionStatus.VERIFIED:
        owner = db.query(User).filter(User.id == action.user_id).first()
        return ActionOut(**{**action.__dict__, "user_name": owner.name if owner else ""})

    action.action_status = ActionStatus.VERIFIED
    action.verified_at = datetime.now(timezone.utc)
    action.verified_by = current_user.id
    if not action.completed_at:
        action.completed_at = action.verified_at
    action.verified_saving_kg = (
        payload.verified_saving_kg if payload.verified_saving_kg is not None else round(action.estimated_saving_kg, 2)
    )
    points = payload.points_awarded if payload.points_awarded is not None else 60
    action.points_awarded = points
    if payload.evidence_note:
        action.evidence_note = payload.evidence_note.strip()

    owner_mem = (
        db.query(Membership)
        .filter(Membership.community_id == action.community_id, Membership.user_id == action.user_id)
        .first()
    )
    if owner_mem:
        owner_mem.eco_points += points

    db.commit()
    refresh_impact_records(db, action.community_id)
    db.refresh(action)
    owner = db.query(User).filter(User.id == action.user_id).first()
    return ActionOut(**{**action.__dict__, "user_name": owner.name if owner else ""})
