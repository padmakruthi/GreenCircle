from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_membership
from app.database import get_db
from app.models.entities import Activity, CarbonFactor, User
from app.schemas.schemas import ActivityCreate, ActivityOut, CarbonFactorOut
from app.services.carbon_engine import (
    calculate_emissions,
    get_carbon_history,
    get_community_carbon_summary,
    get_emission_hotspots,
    get_factor,
)

router = APIRouter(tags=["Carbon Assessment"])


@router.get("/carbon-factors", response_model=List[CarbonFactorOut])
def list_carbon_factors(db: Session = Depends(get_db)):
    return (
        db.query(CarbonFactor)
        .filter(CarbonFactor.is_active.is_(True))
        .order_by(CarbonFactor.category.asc(), CarbonFactor.subtype.asc())
        .all()
    )


@router.post("/activities", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
def submit_activity(
    payload: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(payload.community_id, current_user, db, require_active=True)
    try:
        factor = get_factor(db, payload.category, payload.subtype)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    emissions = calculate_emissions(payload.activity_value, factor.factor_kg_per_unit)
    quality = payload.data_quality.upper() if payload.data_quality else "ESTIMATED"
    if quality not in {"MEASURED", "ESTIMATED", "SIMULATED"}:
        quality = "ESTIMATED"

    activity = Activity(
        community_id=payload.community_id,
        user_id=current_user.id,
        category=payload.category,
        subtype=factor.subtype,
        activity_value=payload.activity_value,
        unit=factor.unit,
        # Snapshot emission factor and source so historical records never shift silently
        emission_factor=factor.factor_kg_per_unit,
        factor_source=factor.source,
        factor_version=factor.version,
        emissions_kg=emissions,
        data_quality=quality,
        is_baseline=payload.is_baseline,
        note=payload.note.strip(),
        activity_date=payload.activity_date or date.today(),
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)

    return ActivityOut(
        **{
            **activity.__dict__,
            "user_name": current_user.name,
        }
    )


@router.get("/activities", response_model=List[ActivityOut])
def list_my_activities(
    community_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Activity).filter(Activity.user_id == current_user.id)
    if community_id:
        require_membership(community_id, current_user, db, require_active=True)
        q = q.filter(Activity.community_id == community_id)
    rows = q.order_by(Activity.activity_date.desc(), Activity.created_at.desc()).limit(200).all()
    return [ActivityOut(**{**r.__dict__, "user_name": current_user.name}) for r in rows]


@router.get("/communities/{community_id}/activities", response_model=List[ActivityOut])
def list_community_activities(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    rows = (
        db.query(Activity, User.name)
        .join(User, User.id == Activity.user_id)
        .filter(Activity.community_id == community_id)
        .order_by(Activity.activity_date.desc(), Activity.created_at.desc())
        .limit(200)
        .all()
    )
    return [ActivityOut(**{**a.__dict__, "user_name": name}) for a, name in rows]


@router.get("/communities/{community_id}/carbon-summary")
def carbon_summary(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return get_community_carbon_summary(db, community_id, user_id=current_user.id)


@router.get("/communities/{community_id}/emission-hotspots")
def emission_hotspots(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return get_emission_hotspots(db, community_id)


@router.get("/communities/{community_id}/carbon-history")
def carbon_history(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return get_carbon_history(db, community_id)
