import math
import re
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.entities import Membership, Ride, RideRequest, RideRequestStatus, RideStatus

# Avoided emission factor estimates when a passenger shares a ride instead of driving solo
VEHICLE_AVOIDED_FACTOR = {
    "Petrol Car": 0.171,
    "Diesel Car": 0.168,
    "EV Car": 0.053,
    "SUV": 0.215,
    "Two-Wheeler": 0.083,
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _token_similarity(a: str, b: str) -> float:
    ta = set(re.findall(r"[a-z0-9]+", (a or "").lower()))
    tb = set(re.findall(r"[a-z0-9]+", (b or "").lower()))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def score_ride_match(
    ride: Ride,
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    origin_lat: Optional[float] = None,
    origin_lng: Optional[float] = None,
    preferred_time: Optional[datetime] = None,
) -> Tuple[float, List[str]]:
    """
    Explainable smart commute matching algorithm:
      - Origin proximity / hub similarity (40 pts)
      - Destination similarity (30 pts)
      - Departure time compatibility (20 pts)
      - Recurring route & open-seat bonus (10 pts)
    """
    reasons: List[str] = []
    score = 0.0

    # 1. Origin scoring (40 pts)
    if origin_lat is not None and origin_lng is not None and ride.origin_lat is not None and ride.origin_lng is not None:
        dist = haversine_km(origin_lat, origin_lng, ride.origin_lat, ride.origin_lng)
        if dist <= 1.0:
            score += 40
            reasons.append(f"Start hub is within {dist:.1f} km")
        elif dist <= 3.0:
            score += 32
            reasons.append(f"Start hub is {dist:.1f} km away (low detour)")
        elif dist <= 6.0:
            score += 20
            reasons.append(f"Start hub is {dist:.1f} km away (moderate detour)")
        else:
            score += 6
            reasons.append(f"Start hub is {dist:.1f} km away")
    elif origin:
        sim = _token_similarity(origin, ride.origin)
        if origin.lower() in ride.origin.lower() or ride.origin.lower() in origin.lower():
            sim = max(sim, 0.85)
        pts = round(sim * 40, 1)
        score += pts
        if sim >= 0.5:
            reasons.append(f"Strong starting hub match ({ride.origin})")
        elif sim > 0:
            reasons.append(f"Partial starting hub overlap ({ride.origin})")
    else:
        score += 24
        reasons.append("Open starting hub filter")

    # 2. Destination scoring (30 pts)
    if destination:
        sim = _token_similarity(destination, ride.destination)
        if destination.lower() in ride.destination.lower() or ride.destination.lower() in destination.lower():
            sim = max(sim, 0.9)
        pts = round(sim * 30, 1)
        score += pts
        if sim >= 0.5:
            reasons.append(f"Matching destination ({ride.destination})")
    else:
        score += 20

    # 3. Time compatibility (20 pts)
    if preferred_time:
        ride_t = ride.departure_time
        if ride_t.tzinfo is None:
            ride_t = ride_t.replace(tzinfo=timezone.utc)
        pref_t = preferred_time
        if pref_t.tzinfo is None:
            pref_t = pref_t.replace(tzinfo=timezone.utc)
        diff_min = abs((ride_t - pref_t).total_seconds()) / 60.0
        if diff_min <= 15:
            score += 20
            reasons.append(f"Departure within {int(diff_min)} min")
        elif diff_min <= 30:
            score += 15
            reasons.append(f"Departure within {int(diff_min)} min")
        elif diff_min <= 60:
            score += 10
            reasons.append(f"Departure within {int(diff_min)} min")
        elif diff_min <= 120:
            score += 4
            reasons.append(f"Departure ~{int(diff_min)} min apart")
    else:
        score += 12

    # 4. Recurring + available seat bonus (10 pts)
    if ride.is_recurring:
        score += 6
        reasons.append("Recurring commute route")
    if ride.available_seats >= 2:
        score += 4
        reasons.append(f"{ride.available_seats} seats open")
    elif ride.available_seats == 1:
        score += 2

    return round(min(100.0, score), 1), reasons


def finalize_two_way_confirmation(db: Session, ride: Ride) -> dict:
    """
    Two-way ride confirmation logic (New feature):
    Points and avoided CO2e are awarded ONLY after the driver AND at least one
    accepted passenger both confirm the completed trip.
    """
    accepted_requests = (
        db.query(RideRequest)
        .filter(RideRequest.ride_id == ride.id, RideRequest.status == RideRequestStatus.ACCEPTED)
        .all()
    )
    confirmed_passengers = [r for r in accepted_requests if r.passenger_confirmed]

    if ride.points_awarded:
        return {
            "status": "ALREADY_VERIFIED",
            "driver_confirmed": ride.driver_confirmed,
            "confirmed_passengers": len(confirmed_passengers),
            "avoided_co2_kg": ride.avoided_co2_kg,
        }

    if ride.driver_confirmed and len(confirmed_passengers) >= 1:
        factor = VEHICLE_AVOIDED_FACTOR.get(ride.vehicle_type, 0.171)
        # Each confirmed passenger avoids one estimated solo commute trip
        avoided = round(ride.distance_km * factor * len(confirmed_passengers), 2)
        ride.avoided_co2_kg = avoided
        ride.status = RideStatus.COMPLETED
        ride.points_awarded = True

        # Award verified eco points: driver gets 30 + 10 per confirmed rider; each confirmed rider gets 25
        driver_membership = (
            db.query(Membership)
            .filter(Membership.community_id == ride.community_id, Membership.user_id == ride.driver_id)
            .first()
        )
        if driver_membership:
            driver_membership.eco_points += 30 + 10 * len(confirmed_passengers)

        for req in confirmed_passengers:
            p_mem = (
                db.query(Membership)
                .filter(Membership.community_id == ride.community_id, Membership.user_id == req.passenger_id)
                .first()
            )
            if p_mem:
                p_mem.eco_points += 25

        db.commit()
        return {
            "status": "TWO_WAY_VERIFIED",
            "driver_confirmed": True,
            "confirmed_passengers": len(confirmed_passengers),
            "avoided_co2_kg": avoided,
        }

    db.commit()
    return {
        "status": "AWAITING_COUNTERPARTY",
        "driver_confirmed": ride.driver_confirmed,
        "confirmed_passengers": len(confirmed_passengers),
        "avoided_co2_kg": ride.avoided_co2_kg,
    }
