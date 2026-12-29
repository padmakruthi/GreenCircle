import secrets
import string
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_admin, require_membership
from app.database import get_db
from app.models.entities import (
    CouponRedemption,
    RewardCoupon,
    User,
    WeatherAlert,
)
from app.schemas.schemas import (
    RewardCouponCreate,
    RewardCouponOut,
    WeatherAlertCreate,
    WeatherAlertOut,
)

router = APIRouter(tags=["Supporting Features (Rewards & Weather Alerts)"])


def _voucher_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "GC-RWD-" + "".join(secrets.choice(alphabet) for _ in range(6))


@router.get("/communities/{community_id}/rewards", response_model=List[RewardCouponOut])
def list_rewards(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return (
        db.query(RewardCoupon)
        .filter(RewardCoupon.community_id == community_id, RewardCoupon.is_active.is_(True))
        .order_by(RewardCoupon.points_cost.asc())
        .all()
    )


@router.post("/communities/{community_id}/rewards", response_model=RewardCouponOut, status_code=status.HTTP_201_CREATED)
def create_reward(
    community_id: str,
    payload: RewardCouponCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(community_id, current_user, db)
    coupon = RewardCoupon(
        community_id=community_id,
        title=payload.title.strip(),
        partner=payload.partner.strip(),
        discount_label=payload.discount_label.strip(),
        description=payload.description.strip(),
        points_cost=payload.points_cost,
        stock=payload.stock,
        is_active=True,
    )
    db.add(coupon)
    db.commit()
    db.refresh(coupon)
    return coupon


@router.post("/rewards/{coupon_id}/redeem")
def redeem_reward(
    coupon_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    coupon = db.query(RewardCoupon).filter(RewardCoupon.id == coupon_id, RewardCoupon.is_active.is_(True)).first()
    if not coupon:
        raise HTTPException(status_code=404, detail="Reward coupon not found")
    membership = require_membership(coupon.community_id, current_user, db, require_active=True)

    if coupon.stock <= 0:
        raise HTTPException(status_code=400, detail="This reward is out of stock")
    if membership.eco_points < coupon.points_cost:
        raise HTTPException(
            status_code=400,
            detail=f"Need {coupon.points_cost} verified points (you have {membership.eco_points})",
        )

    membership.eco_points -= coupon.points_cost
    coupon.stock -= 1
    redemption = CouponRedemption(
        coupon_id=coupon.id,
        user_id=current_user.id,
        community_id=coupon.community_id,
        points_spent=coupon.points_cost,
        voucher_code=_voucher_code(),
    )
    db.add(redemption)
    db.commit()
    db.refresh(redemption)
    return {
        "voucher_code": redemption.voucher_code,
        "coupon_title": coupon.title,
        "partner": coupon.partner,
        "discount_label": coupon.discount_label,
        "points_spent": redemption.points_spent,
        "remaining_points": membership.eco_points,
        "redeemed_at": redemption.redeemed_at.isoformat(),
    }


@router.get("/communities/{community_id}/redemptions")
def list_my_redemptions(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    rows = (
        db.query(CouponRedemption, RewardCoupon)
        .join(RewardCoupon, RewardCoupon.id == CouponRedemption.coupon_id)
        .filter(
            CouponRedemption.community_id == community_id,
            CouponRedemption.user_id == current_user.id,
        )
        .order_by(CouponRedemption.redeemed_at.desc())
        .all()
    )
    return [
        {
            "id": red.id,
            "voucher_code": red.voucher_code,
            "coupon_title": c.title,
            "partner": c.partner,
            "discount_label": c.discount_label,
            "points_spent": red.points_spent,
            "redeemed_at": red.redeemed_at.isoformat(),
        }
        for red, c in rows
    ]


@router.get("/communities/{community_id}/weather-alerts", response_model=List[WeatherAlertOut])
def list_weather_alerts(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    return (
        db.query(WeatherAlert)
        .filter(WeatherAlert.community_id == community_id)
        .order_by(WeatherAlert.is_active.desc(), WeatherAlert.created_at.desc())
        .all()
    )


@router.post("/communities/{community_id}/weather-alerts", response_model=WeatherAlertOut, status_code=status.HTTP_201_CREATED)
def create_weather_alert(
    community_id: str,
    payload: WeatherAlertCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(community_id, current_user, db)
    alert = WeatherAlert(
        community_id=community_id,
        alert_type=payload.alert_type.upper(),
        severity=payload.severity.upper(),
        title=payload.title.strip(),
        message=payload.message.strip(),
        travel_advice=payload.travel_advice.strip(),
        temperature_c=payload.temperature_c,
        rainfall_mm=payload.rainfall_mm,
        source="ADMIN_ADVISORY_SIMULATED",
        is_active=True,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@router.patch("/weather-alerts/{alert_id}/toggle", response_model=WeatherAlertOut)
def toggle_weather_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    alert = db.query(WeatherAlert).filter(WeatherAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Weather alert not found")
    require_admin(alert.community_id, current_user, db)
    alert.is_active = not alert.is_active
    db.commit()
    db.refresh(alert)
    return alert
