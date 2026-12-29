from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_membership
from app.database import get_db
from app.models.entities import Ride, RideRequest, RideRequestStatus, RideStatus, User
from app.schemas.schemas import (
    RideCreate,
    RideOut,
    RideRequestCreate,
    RideRequestOut,
    RideRequestUpdate,
)
from app.services.carpool_engine import finalize_two_way_confirmation, score_ride_match
from app.services.impact_engine import refresh_impact_records

router = APIRouter(tags=["Smart Carpool"])


def _serialize_ride(
    ride: Ride,
    db: Session,
    match_score: Optional[float] = None,
    match_reasons: Optional[List[str]] = None,
) -> RideOut:
    driver = db.query(User).filter(User.id == ride.driver_id).first()
    reqs = (
        db.query(RideRequest, User.name)
        .join(User, User.id == RideRequest.passenger_id)
        .filter(RideRequest.ride_id == ride.id)
        .order_by(RideRequest.created_at.asc())
        .all()
    )
    req_out = [
        RideRequestOut(
            id=rq.id,
            ride_id=rq.ride_id,
            passenger_id=rq.passenger_id,
            passenger_name=name,
            pickup_hub=rq.pickup_hub,
            pickup_lat=rq.pickup_lat,
            pickup_lng=rq.pickup_lng,
            preferred_time=rq.preferred_time,
            status=rq.status,
            passenger_confirmed=rq.passenger_confirmed,
            passenger_confirmed_at=rq.passenger_confirmed_at,
            created_at=rq.created_at,
        )
        for rq, name in reqs
    ]
    return RideOut(
        id=ride.id,
        community_id=ride.community_id,
        driver_id=ride.driver_id,
        driver_name=driver.name if driver else "Member",
        origin=ride.origin,
        origin_lat=ride.origin_lat,
        origin_lng=ride.origin_lng,
        destination=ride.destination,
        dest_lat=ride.dest_lat,
        dest_lng=ride.dest_lng,
        departure_time=ride.departure_time,
        available_seats=ride.available_seats,
        total_seats=ride.total_seats,
        vehicle_type=ride.vehicle_type,
        distance_km=ride.distance_km,
        is_recurring=ride.is_recurring,
        driver_confirmed=ride.driver_confirmed,
        driver_confirmed_at=ride.driver_confirmed_at,
        avoided_co2_kg=ride.avoided_co2_kg,
        points_awarded=ride.points_awarded,
        status=ride.status,
        match_score=match_score,
        match_reasons=match_reasons,
        requests=req_out,
        created_at=ride.created_at,
    )


@router.post("/rides", response_model=RideOut, status_code=status.HTTP_201_CREATED)
def offer_ride(
    payload: RideCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(payload.community_id, current_user, db, require_active=True)
    ride = Ride(
        community_id=payload.community_id,
        driver_id=current_user.id,
        origin=payload.origin.strip(),
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        destination=payload.destination.strip(),
        dest_lat=payload.dest_lat,
        dest_lng=payload.dest_lng,
        departure_time=payload.departure_time,
        available_seats=payload.available_seats,
        total_seats=payload.available_seats,
        vehicle_type=payload.vehicle_type,
        distance_km=payload.distance_km,
        is_recurring=payload.is_recurring,
        status=RideStatus.OPEN,
    )
    db.add(ride)
    db.commit()
    db.refresh(ride)
    return _serialize_ride(ride, db)


@router.get("/rides", response_model=List[RideOut])
def list_rides(
    community_id: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    rides = (
        db.query(Ride)
        .filter(Ride.community_id == community_id)
        .order_by(Ride.departure_time.asc())
        .all()
    )
    return [_serialize_ride(r, db) for r in rides]


@router.get("/rides/matches", response_model=List[RideOut])
def find_matching_rides(
    community_id: str = Query(...),
    origin: Optional[str] = Query(default=None),
    destination: Optional[str] = Query(default=None),
    origin_lat: Optional[float] = Query(default=None),
    origin_lng: Optional[float] = Query(default=None),
    preferred_time: Optional[datetime] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    rides = (
        db.query(Ride)
        .filter(
            Ride.community_id == community_id,
            Ride.status == RideStatus.OPEN,
            Ride.available_seats > 0,
        )
        .all()
    )
    scored = []
    for r in rides:
        score, reasons = score_ride_match(
            r,
            origin=origin,
            destination=destination,
            origin_lat=origin_lat,
            origin_lng=origin_lng,
            preferred_time=preferred_time,
        )
        scored.append(_serialize_ride(r, db, match_score=score, match_reasons=reasons))
    scored.sort(key=lambda item: item.match_score or 0.0, reverse=True)
    return scored


@router.post("/rides/{ride_id}/requests", response_model=RideRequestOut, status_code=status.HTTP_201_CREATED)
def request_seat(
    ride_id: str,
    payload: RideRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    require_membership(ride.community_id, current_user, db, require_active=True)
    if ride.driver_id == current_user.id:
        raise HTTPException(status_code=400, detail="Drivers cannot request a seat on their own ride")
    if ride.status != RideStatus.OPEN or ride.available_seats <= 0:
        raise HTTPException(status_code=400, detail="No seats available on this ride")

    existing = (
        db.query(RideRequest)
        .filter(RideRequest.ride_id == ride_id, RideRequest.passenger_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="You already requested a seat on this ride")

    req = RideRequest(
        ride_id=ride_id,
        passenger_id=current_user.id,
        pickup_hub=payload.pickup_hub.strip() or ride.origin,
        pickup_lat=payload.pickup_lat,
        pickup_lng=payload.pickup_lng,
        preferred_time=payload.preferred_time,
        status=RideRequestStatus.PENDING,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return RideRequestOut(**{**req.__dict__, "passenger_name": current_user.name})


@router.patch("/ride-requests/{request_id}", response_model=RideRequestOut)
def respond_to_request(
    request_id: str,
    payload: RideRequestUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(RideRequest).filter(RideRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Ride request not found")
    ride = db.query(Ride).filter(Ride.id == req.ride_id).first()
    require_membership(ride.community_id, current_user, db, require_active=True)
    if ride.driver_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the driver can accept or reject seat requests")

    if payload.status == RideRequestStatus.ACCEPTED and req.status != RideRequestStatus.ACCEPTED:
        if ride.available_seats <= 0:
            raise HTTPException(status_code=400, detail="Ride is already full")
        ride.available_seats -= 1
        if ride.available_seats == 0:
            ride.status = RideStatus.FULL
    elif payload.status == RideRequestStatus.REJECTED and req.status == RideRequestStatus.ACCEPTED:
        ride.available_seats += 1
        if ride.status == RideStatus.FULL:
            ride.status = RideStatus.OPEN

    req.status = payload.status
    db.commit()
    db.refresh(req)
    passenger = db.query(User).filter(User.id == req.passenger_id).first()
    return RideRequestOut(**{**req.__dict__, "passenger_name": passenger.name if passenger else "Member"})


@router.patch("/rides/{ride_id}/complete")
def complete_ride(
    ride_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Driver confirms trip completion (first half of two-way confirmation)."""
    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    require_membership(ride.community_id, current_user, db, require_active=True)
    if ride.driver_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the driver can confirm the driver side of this trip")

    ride.driver_confirmed = True
    ride.driver_confirmed_at = datetime.now(timezone.utc)
    result = finalize_two_way_confirmation(db, ride)
    if result["status"] == "TWO_WAY_VERIFIED":
        refresh_impact_records(db, ride.community_id)
    return {**result, "ride": _serialize_ride(ride, db)}


@router.patch("/rides/{ride_id}/confirm")
def confirm_ride_two_way(
    ride_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Two-way ride confirmation endpoint:
    - If caller is the driver -> sets driver_confirmed = True
    - If caller is an accepted passenger -> sets passenger_confirmed = True
    Points & avoided CO2e unlock ONLY once BOTH sides confirm.
    """
    ride = db.query(Ride).filter(Ride.id == ride_id).first()
    if not ride:
        raise HTTPException(status_code=404, detail="Ride not found")
    require_membership(ride.community_id, current_user, db, require_active=True)

    now = datetime.now(timezone.utc)
    if ride.driver_id == current_user.id:
        ride.driver_confirmed = True
        ride.driver_confirmed_at = now
    else:
        req = (
            db.query(RideRequest)
            .filter(
                RideRequest.ride_id == ride_id,
                RideRequest.passenger_id == current_user.id,
                RideRequest.status == RideRequestStatus.ACCEPTED,
            )
            .first()
        )
        if not req:
            raise HTTPException(
                status_code=403,
                detail="Only the driver or an accepted passenger can confirm this trip",
            )
        req.passenger_confirmed = True
        req.passenger_confirmed_at = now

    result = finalize_two_way_confirmation(db, ride)
    if result["status"] == "TWO_WAY_VERIFIED":
        refresh_impact_records(db, ride.community_id)
    return {**result, "ride": _serialize_ride(ride, db)}
