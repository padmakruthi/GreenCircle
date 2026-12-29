from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_membership
from app.database import get_db
from app.models.entities import User
from app.services.impact_engine import (
    calculate_future_scenario,
    generate_impact_report,
    get_community_impact,
    get_monthly_impact,
)

router = APIRouter(tags=["Impact Analytics"])


@router.get("/communities/{community_id}/impact")
def community_impact(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return get_community_impact(db, community_id)


@router.get("/communities/{community_id}/impact/monthly")
def community_monthly_impact(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return get_monthly_impact(db, community_id)


@router.get("/communities/{community_id}/impact/report")
def community_impact_report(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    try:
        return generate_impact_report(db, community_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/communities/{community_id}/impact/scenario")
def community_future_scenario(
    community_id: str,
    carpool_adoption_pct: float = Query(default=30.0, ge=0, le=100),
    electricity_cut_pct: float = Query(default=15.0, ge=0, le=100),
    waste_compost_pct: float = Query(default=50.0, ge=0, le=100),
    water_cut_pct: float = Query(default=10.0, ge=0, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return calculate_future_scenario(
        db,
        community_id,
        carpool_adoption_pct=carpool_adoption_pct,
        electricity_cut_pct=electricity_cut_pct,
        waste_compost_pct=waste_compost_pct,
        water_cut_pct=water_cut_pct,
    )
