import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["AUTO_SEED_DEMO_DATA"] = "false"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services.carbon_engine import calculate_emissions, ensure_carbon_factors
from app.services.carpool_engine import haversine_km
from app.services.recommendation_engine import compute_priority_score
from app.services.seed import seed_demo_data


def _setup_test_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()
    ensure_carbon_factors(db)
    seed_demo_data(db)
    db.close()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_core_formulas():
    assert calculate_emissions(100, 0.171) == 17.1
    assert compute_priority_score(100, 100, 100, 100) == 100.0
    assert compute_priority_score(80, 60, 50, 40) == 64.0
    # Hitech City Metro to Gachibowli Campus approx 4 km
    dist = haversine_km(17.4435, 78.3870, 17.4401, 78.3489)
    assert 3.0 < dist < 5.5


def test_end_to_end_story_and_two_way_carpool():
    client = _setup_test_client()

    # 1. Admin login & verify dual pilots exist
    r = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@greencircle.edu", "password": "GreenCircle123!"},
    )
    assert r.status_code == 200
    admin_token = r.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    comms = client.get("/api/v1/communities", headers=admin_headers).json()
    assert len(comms) == 2
    college = next(c for c in comms if c["community_type"] == "COLLEGE")
    cid = college["id"]

    # 2. Carbon summary identifies TRANSPORT as #1 hotspot
    summary = client.get(f"/api/v1/communities/{cid}/carbon-summary", headers=admin_headers).json()
    assert summary["top_hotspot"]["category"] == "TRANSPORT"
    assert summary["avoided_emissions_kg"] > 0

    # 3. Submit activity and confirm immutable factor snapshot
    act = client.post(
        "/api/v1/activities",
        headers=admin_headers,
        json={
            "community_id": cid,
            "category": "TRANSPORT",
            "subtype": "petrol_car",
            "activity_value": 50,
            "data_quality": "MEASURED",
        },
    )
    assert act.status_code == 201
    assert act.json()["emissions_kg"] == 8.55
    assert act.json()["factor_version"] == "GC-EF-2026.1"

    # 4. Generate AI recommendations and confirm priority formula
    recs = client.post(f"/api/v1/communities/{cid}/recommendations/generate", headers=admin_headers).json()
    assert len(recs) >= 4
    top = recs[0]
    expected = round(
        0.4 * top["impact_score"]
        + 0.3 * top["feasibility_score"]
        + 0.2 * top["participation_score"]
        + 0.1 * top["confidence_score"],
        1,
    )
    assert abs(top["priority_score"] - expected) <= 0.2

    # 5. Passenger (Aarav) login, test smart commute match & TWO-WAY confirmation
    ra = client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@greencircle.edu", "password": "GreenCircle123!"},
    )
    aarav_headers = {"Authorization": f"Bearer {ra.json()['access_token']}"}
    matches = client.get(
        f"/api/v1/rides/matches?community_id={cid}&origin=Hitech&destination=Gachibowli",
        headers=aarav_headers,
    ).json()
    assert len(matches) >= 1
    assert matches[0]["match_score"] > 50

    # Create a fresh ride by admin, request by Aarav, accept, confirm one side -> NOT awarded yet,
    # confirm second side -> TWO_WAY_VERIFIED!
    new_ride = client.post(
        "/api/v1/rides",
        headers=admin_headers,
        json={
            "community_id": cid,
            "origin": "Hitech City Metro Hub",
            "origin_lat": 17.4435,
            "origin_lng": 78.3870,
            "destination": "Gachibowli Campus Gate",
            "dest_lat": 17.4401,
            "dest_lng": 78.3489,
            "departure_time": (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat(),
            "available_seats": 2,
            "vehicle_type": "Petrol Car",
            "distance_km": 10.0,
        },
    ).json()
    req = client.post(
        f"/api/v1/rides/{new_ride['id']}/requests",
        headers=aarav_headers,
        json={"pickup_hub": "Hitech City Metro Hub"},
    ).json()
    client.patch(
        f"/api/v1/ride-requests/{req['id']}",
        headers=admin_headers,
        json={"status": "ACCEPTED"},
    )
    # Driver confirms first -> still awaiting passenger
    c1 = client.patch(f"/api/v1/rides/{new_ride['id']}/confirm", headers=admin_headers).json()
    assert c1["status"] == "AWAITING_COUNTERPARTY"
    assert c1["avoided_co2_kg"] == 0.0
    # Passenger confirms second -> TWO_WAY_VERIFIED!
    c2 = client.patch(f"/api/v1/rides/{new_ride['id']}/confirm", headers=aarav_headers).json()
    assert c2["status"] == "TWO_WAY_VERIFIED"
    assert c2["avoided_co2_kg"] == 1.71

    # 6. Scenario calculator & impact report & supporting rewards/weather
    scen = client.get(
        f"/api/v1/communities/{cid}/impact/scenario?carpool_adoption_pct=40",
        headers=admin_headers,
    ).json()
    assert scen["type"] == "DETERMINISTIC_SCENARIO_ESTIMATE"
    assert scen["projected_saving_kg"] > 0

    rewards = client.get(f"/api/v1/communities/{cid}/rewards", headers=aarav_headers).json()
    assert len(rewards) >= 1
    redeem = client.post(f"/api/v1/rewards/{rewards[0]['id']}/redeem", headers=aarav_headers)
    assert redeem.status_code == 200
    assert redeem.json()["voucher_code"].startswith("GC-RWD-")

    alerts = client.get(f"/api/v1/communities/{cid}/weather-alerts", headers=aarav_headers).json()
    assert len(alerts) >= 1
