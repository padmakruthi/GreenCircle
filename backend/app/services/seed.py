from datetime import date, datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.models.entities import (
    Action,
    ActionStatus,
    Activity,
    ActivityCategory,
    Community,
    CommunityType,
    Event,
    EventParticipant,
    EventStatus,
    Membership,
    MembershipRole,
    MembershipStatus,
    Recommendation,
    RecommendationStatus,
    RewardCoupon,
    Ride,
    RideRequest,
    RideRequestStatus,
    RideStatus,
    User,
    WeatherAlert,
)
from app.services.carbon_engine import calculate_emissions, ensure_carbon_factors, get_factor
from app.services.impact_engine import refresh_impact_records
from app.services.recommendation_engine import generate_recommendations


def seed_demo_data(db: Session) -> None:
    """
    Seeds dual-pilot demo communities if database is empty:
      1. Primary pilot: Greenfield Institute of Technology (COLLEGE, invite: GIT-CAMPUS)
      2. Secondary pilot: Sunrise Residency Colony (RESIDENTIAL, invite: SUNRISE-RES)
    All seeded records are explicitly flagged as demo/simulated data.
    """
    ensure_carbon_factors(db)

    if db.query(Community).first() is not None:
        return

    now = datetime.now(timezone.utc)
    today = date.today()
    pw_hash = hash_password("GreenCircle123!")

    # --- Users ---
    admin = User(name="Dr. Ananya Rao", email="admin@greencircle.edu", password_hash=pw_hash)
    aarav = User(name="Aarav Sharma", email="aarav@greencircle.edu", password_hash=pw_hash)
    priya = User(name="Priya Nair", email="priya@greencircle.edu", password_hash=pw_hash)
    rohan = User(name="Rohan Kulkarni", email="rohan@greencircle.edu", password_hash=pw_hash)
    meera = User(name="Meera Iyer", email="meera@greencircle.edu", password_hash=pw_hash)
    kabir = User(name="Kabir Verma", email="kabir@greencircle.edu", password_hash=pw_hash)
    db.add_all([admin, aarav, priya, rohan, meera, kabir])
    db.flush()

    # --- Two communities on ONE shared platform (Hyderabad Pilots) ---
    college = Community(
        name="Greenfield Institute of Technology",
        community_type=CommunityType.COLLEGE,
        location="Gachibowli, Hyderabad (Campus Pilot)",
        description="Primary hackathon pilot demonstrating campus commute carpooling across Hyderabad hubs, energy drives, and No-Vehicle Days. Sample values are simulated estimates.",
        invite_code="GIT-CAMPUS",
        is_demo_data=True,
    )
    colony = Community(
        name="Sunrise Residency Colony",
        community_type=CommunityType.RESIDENTIAL,
        location="Kondapur, Hyderabad (Colony Pilot)",
        description="Secondary deployment scenario proving the exact same platform manages residential apartments and colonies without a separate codebase.",
        invite_code="SUNRISE-RES",
        is_demo_data=True,
    )
    db.add_all([college, colony])
    db.flush()

    # --- Memberships ---
    db.add_all(
        [
            Membership(user_id=admin.id, community_id=college.id, role=MembershipRole.ADMIN, status=MembershipStatus.ACTIVE, eco_points=190),
            Membership(user_id=aarav.id, community_id=college.id, role=MembershipRole.MEMBER, status=MembershipStatus.ACTIVE, eco_points=145),
            Membership(user_id=priya.id, community_id=college.id, role=MembershipRole.MEMBER, status=MembershipStatus.ACTIVE, eco_points=120),
            Membership(user_id=rohan.id, community_id=college.id, role=MembershipRole.MEMBER, status=MembershipStatus.ACTIVE, eco_points=85),
            Membership(user_id=kabir.id, community_id=college.id, role=MembershipRole.MEMBER, status=MembershipStatus.PENDING, eco_points=0),
            # Secondary residential colony memberships
            Membership(user_id=admin.id, community_id=colony.id, role=MembershipRole.ADMIN, status=MembershipStatus.ACTIVE, eco_points=110),
            Membership(user_id=meera.id, community_id=colony.id, role=MembershipRole.MEMBER, status=MembershipStatus.ACTIVE, eco_points=130),
            Membership(user_id=aarav.id, community_id=colony.id, role=MembershipRole.MEMBER, status=MembershipStatus.ACTIVE, eco_points=40),
        ]
    )
    db.flush()

    def add_act(comm_id, user_id, cat, subtype, value, dt, is_baseline=False, note="", quality="SIMULATED"):
        f = get_factor(db, cat, subtype)
        db.add(
            Activity(
                community_id=comm_id,
                user_id=user_id,
                category=cat,
                subtype=f.subtype,
                activity_value=value,
                unit=f.unit,
                emission_factor=f.factor_kg_per_unit,
                factor_source=f.source,
                factor_version=f.version,
                emissions_kg=calculate_emissions(value, f.factor_kg_per_unit),
                data_quality=quality,
                is_baseline=is_baseline,
                note=note,
                activity_date=dt,
            )
        )

    # --- College Campus Activities: Baseline (2-3 months ago) vs Current (recent 30 days) ---
    # Story: Transport is deliberately the largest hotspot (~52% share)!
    m_base1 = today - timedelta(days=75)
    m_base2 = today - timedelta(days=52)
    m_prev = today - timedelta(days=34)
    m_curr1 = today - timedelta(days=18)
    m_curr2 = today - timedelta(days=10)
    m_curr3 = today - timedelta(days=3)

    # Baseline month (higher solo petrol car commutes + higher grid kWh)
    add_act(college.id, aarav.id, ActivityCategory.TRANSPORT, "petrol_car", 640, m_base1, True, "Baseline solo campus commute log")
    add_act(college.id, priya.id, ActivityCategory.TRANSPORT, "petrol_car", 520, m_base1, True, "Baseline solo commute")
    add_act(college.id, rohan.id, ActivityCategory.TRANSPORT, "two_wheeler", 420, m_base2, True, "Baseline two-wheeler trips")
    add_act(college.id, admin.id, ActivityCategory.ELECTRICITY, "grid_india", 220, m_base1, True, "Baseline department lab estimate")
    add_act(college.id, priya.id, ActivityCategory.ELECTRICITY, "grid_india", 130, m_base2, True, "Baseline hostel wing estimate")
    add_act(college.id, rohan.id, ActivityCategory.WASTE, "landfill_mixed", 110, m_base2, True, "Baseline canteen mixed waste")
    add_act(college.id, aarav.id, ActivityCategory.WATER, "municipal", 18000, m_base2, True, "Baseline hostel block supply")

    # Intermediate month (part of baseline ramp-down transition)
    add_act(college.id, aarav.id, ActivityCategory.TRANSPORT, "petrol_car", 420, m_prev, True, "Pre-challenge solo commutes")
    add_act(college.id, priya.id, ActivityCategory.TRANSPORT, "bus", 260, m_prev, True, "Early transit shift trial")
    add_act(college.id, admin.id, ActivityCategory.ELECTRICITY, "grid_india", 110, m_prev, True, "Baseline lab energy tracking")
    add_act(college.id, rohan.id, ActivityCategory.WASTE, "landfill_mixed", 45, m_prev, True, "Baseline mixed waste log")

    # Current period (Transport clearly #1 hotspot so AI recommends Carpool + No-Vehicle Day first!)
    add_act(college.id, aarav.id, ActivityCategory.TRANSPORT, "petrol_car", 490, m_curr1, False, "Daily Hitech City -> Gachibowli commute")
    add_act(college.id, priya.id, ActivityCategory.TRANSPORT, "petrol_car", 420, m_curr2, False, "KPHB -> Gachibowli solo car trips")
    add_act(college.id, rohan.id, ActivityCategory.TRANSPORT, "two_wheeler", 340, m_curr3, False, "Mehdipatnam -> Gachibowli commute")
    add_act(college.id, admin.id, ActivityCategory.TRANSPORT, "metro", 160, m_curr2, False, "Hyderabad Metro Blue Line log")
    add_act(college.id, admin.id, ActivityCategory.ELECTRICITY, "grid_india", 125, m_curr1, False, "CS block electricity estimate")
    add_act(college.id, priya.id, ActivityCategory.ELECTRICITY, "solar_rooftop", 110, m_curr3, False, "Rooftop solar offset block")
    add_act(college.id, rohan.id, ActivityCategory.WASTE, "landfill_mixed", 48, m_curr2, False, "Weekly mixed waste")
    add_act(college.id, priya.id, ActivityCategory.WASTE, "composted", 36, m_curr3, False, "Segregated canteen organic waste")
    add_act(college.id, aarav.id, ActivityCategory.WATER, "municipal", 14000, m_curr1, False, "Hostel block water meter est.")
    add_act(college.id, admin.id, ActivityCategory.WATER, "heated", 420, m_curr3, False, "Heated washroom water estimate")

    # --- Secondary Residential Colony Activities (Electricity is #1 hotspot here!) ---
    add_act(colony.id, admin.id, ActivityCategory.ELECTRICITY, "grid_india", 480, m_base1, True, "Baseline apartment common areas")
    add_act(colony.id, meera.id, ActivityCategory.TRANSPORT, "petrol_car", 180, m_base1, True, "Baseline resident commutes")
    add_act(colony.id, meera.id, ActivityCategory.WASTE, "landfill_mixed", 85, m_base1, True, "Baseline colony landfill waste")
    add_act(colony.id, admin.id, ActivityCategory.ELECTRICITY, "grid_india", 380, m_curr1, False, "Common-area AC + lift load")
    add_act(colony.id, meera.id, ActivityCategory.TRANSPORT, "petrol_car", 135, m_curr2, False, "Weekday office commute")
    add_act(colony.id, aarav.id, ActivityCategory.WASTE, "composted", 40, m_curr2, False, "Compost pit pilot")
    add_act(colony.id, meera.id, ActivityCategory.WATER, "municipal", 22000, m_curr2, False, "Borewell/municipal supply est.")
    db.flush()

    # --- Smart Carpool Rides (Hyderabad hub-level coordinates only — never home addresses!) ---
    r1 = Ride(
        community_id=college.id,
        driver_id=priya.id,
        origin="Hitech City Metro Hub",
        origin_lat=17.4435,
        origin_lng=78.3870,
        destination="Gachibowli Campus Gate",
        dest_lat=17.4401,
        dest_lng=78.3489,
        departure_time=now + timedelta(days=1, hours=2),
        available_seats=2,
        total_seats=3,
        vehicle_type="Petrol Car",
        distance_km=6.2,
        is_recurring=True,
        status=RideStatus.OPEN,
    )
    r2 = Ride(
        community_id=college.id,
        driver_id=rohan.id,
        origin="KPHB Metro Hub",
        origin_lat=17.4933,
        origin_lng=78.3996,
        destination="Gachibowli Campus Gate",
        dest_lat=17.4401,
        dest_lng=78.3489,
        departure_time=now + timedelta(days=1, hours=2, minutes=15),
        available_seats=3,
        total_seats=3,
        vehicle_type="Petrol Car",
        distance_km=10.4,
        is_recurring=True,
        status=RideStatus.OPEN,
    )
    r3 = Ride(
        community_id=college.id,
        driver_id=admin.id,
        origin="Mehdipatnam Pillar Hub",
        origin_lat=17.3951,
        origin_lng=78.4310,
        destination="Gachibowli Campus Gate",
        dest_lat=17.4401,
        dest_lng=78.3489,
        departure_time=now + timedelta(hours=18),
        available_seats=1,
        total_seats=2,
        vehicle_type="EV Car",
        distance_km=12.8,
        is_recurring=True,
        driver_confirmed=True,
        driver_confirmed_at=now - timedelta(hours=2),
        status=RideStatus.OPEN,
    )
    # Already two-way verified carpool trip contributing to avoided CO2e
    r4 = Ride(
        community_id=college.id,
        driver_id=aarav.id,
        origin="Ameerpet Metro Hub",
        origin_lat=17.4375,
        origin_lng=78.4482,
        destination="Gachibowli Campus Gate",
        dest_lat=17.4401,
        dest_lng=78.3489,
        departure_time=now - timedelta(days=2),
        available_seats=0,
        total_seats=2,
        vehicle_type="Petrol Car",
        distance_km=13.5,
        is_recurring=True,
        driver_confirmed=True,
        driver_confirmed_at=now - timedelta(days=2),
        avoided_co2_kg=4.62,
        points_awarded=True,
        status=RideStatus.COMPLETED,
    )
    # Colony carpool ride
    r_col = Ride(
        community_id=colony.id,
        driver_id=meera.id,
        origin="Sunrise Colony Gate, Kondapur",
        origin_lat=17.4685,
        origin_lng=78.3585,
        destination="Hitech City Metro Hub",
        dest_lat=17.4435,
        dest_lng=78.3870,
        departure_time=now + timedelta(days=1, hours=1),
        available_seats=2,
        total_seats=2,
        vehicle_type="Petrol Car",
        distance_km=5.8,
        is_recurring=True,
        status=RideStatus.OPEN,
    )
    # Live routes from Dundigal (Current Location) -> EVERY Hyderabad hub so any place shows available!
    dundigal_routes = [
        Ride(
            community_id=college.id, driver_id=rohan.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Gachibowli Campus Gate", dest_lat=17.4401, dest_lng=78.3489,
            departure_time=now + timedelta(days=1, hours=1, minutes=30),
            available_seats=3, total_seats=3, vehicle_type="EV Car", distance_km=20.8,
            is_recurring=True, status=RideStatus.OPEN,
        ),
        Ride(
            community_id=college.id, driver_id=priya.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Hitech City Metro Hub", dest_lat=17.4435, dest_lng=78.3870,
            departure_time=now + timedelta(days=1, hours=2),
            available_seats=2, total_seats=3, vehicle_type="Petrol Car", distance_km=17.4,
            is_recurring=True, status=RideStatus.OPEN,
        ),
        Ride(
            community_id=college.id, driver_id=aarav.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="KPHB Metro Hub", dest_lat=17.4933, dest_lng=78.3996,
            departure_time=now + timedelta(hours=6),
            available_seats=1, total_seats=1, vehicle_type="Two-Wheeler", distance_km=9.8,
            is_recurring=True, status=RideStatus.OPEN,
        ),
        Ride(
            community_id=college.id, driver_id=admin.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Ameerpet Metro Hub", dest_lat=17.4375, dest_lng=78.4482,
            departure_time=now + timedelta(days=1, hours=3),
            available_seats=3, total_seats=3, vehicle_type="EV Car", distance_km=18.6,
            is_recurring=True, status=RideStatus.OPEN,
        ),
        Ride(
            community_id=college.id, driver_id=rohan.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Secunderabad Jn Hub", dest_lat=17.4399, dest_lng=78.4983,
            departure_time=now + timedelta(days=1, hours=4),
            available_seats=3, total_seats=3, vehicle_type="Diesel Car", distance_km=16.9,
            is_recurring=False, status=RideStatus.OPEN,
        ),
        Ride(
            community_id=college.id, driver_id=priya.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Mehdipatnam Pillar Hub", dest_lat=17.3951, dest_lng=78.4310,
            departure_time=now + timedelta(days=1, hours=2, minutes=45),
            available_seats=2, total_seats=2, vehicle_type="Petrol Car", distance_km=23.2,
            is_recurring=True, status=RideStatus.OPEN,
        ),
        Ride(
            community_id=college.id, driver_id=admin.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Sunrise Colony Gate, Kondapur", dest_lat=17.4685, dest_lng=78.3585,
            departure_time=now + timedelta(days=1, hours=1),
            available_seats=2, total_seats=2, vehicle_type="EV Car", distance_km=15.6,
            is_recurring=True, status=RideStatus.OPEN,
        ),
        # Also available in the Residential Colony pilot
        Ride(
            community_id=colony.id, driver_id=meera.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Sunrise Colony Gate, Kondapur", dest_lat=17.4685, dest_lng=78.3585,
            departure_time=now + timedelta(days=1, hours=1, minutes=15),
            available_seats=2, total_seats=2, vehicle_type="EV Car", distance_km=15.6,
            is_recurring=True, status=RideStatus.OPEN,
        ),
        Ride(
            community_id=colony.id, driver_id=admin.id,
            origin="Dundigal Hub (Current Location)", origin_lat=17.5546, origin_lng=78.4193,
            destination="Hitech City Metro Hub", dest_lat=17.4435, dest_lng=78.3870,
            departure_time=now + timedelta(days=1, hours=2, minutes=30),
            available_seats=3, total_seats=3, vehicle_type="Petrol Car", distance_km=17.4,
            is_recurring=True, status=RideStatus.OPEN,
        ),
    ]
    db.add_all([r1, r2, r3, r4, r_col, *dundigal_routes])
    db.flush()

    db.add_all(
        [
            RideRequest(
                ride_id=r1.id,
                passenger_id=aarav.id,
                pickup_hub="Hitech City Metro Hub",
                pickup_lat=17.4435,
                pickup_lng=78.3870,
                status=RideRequestStatus.ACCEPTED,
                passenger_confirmed=False,
            ),
            # Waiting for passenger Aarav to confirm -> shows two-way confirmation live!
            RideRequest(
                ride_id=r3.id,
                passenger_id=aarav.id,
                pickup_hub="Mehdipatnam Pillar Hub",
                pickup_lat=17.3951,
                pickup_lng=78.4310,
                status=RideRequestStatus.ACCEPTED,
                passenger_confirmed=False,
            ),
            # Fully verified two-way ride
            RideRequest(
                ride_id=r4.id,
                passenger_id=priya.id,
                pickup_hub="Ameerpet Metro Hub",
                pickup_lat=17.4375,
                pickup_lng=78.4482,
                status=RideRequestStatus.ACCEPTED,
                passenger_confirmed=True,
                passenger_confirmed_at=now - timedelta(days=2),
            ),
            RideRequest(
                ride_id=r4.id,
                passenger_id=rohan.id,
                pickup_hub="Ameerpet Metro Hub",
                pickup_lat=17.4375,
                pickup_lng=78.4482,
                status=RideRequestStatus.ACCEPTED,
                passenger_confirmed=True,
                passenger_confirmed_at=now - timedelta(days=2),
            ),
        ]
    )
    db.flush()

    # --- Community Campaigns / Events ---
    ev1 = Event(
        community_id=college.id,
        title="Campus No-Vehicle Day",
        event_type="NO_VEHICLE_DAY",
        description="Zero solo petrol/diesel vehicles allowed inside the main quad. Walk, cycle, take metro, or use verified shared shuttles.",
        location="Greenfield Main Quad",
        event_date=now + timedelta(days=5),
        estimated_saving_kg_per_participant=3.4,
        points_reward=50,
        created_by=admin.id,
        status=EventStatus.UPCOMING,
    )
    ev2 = Event(
        community_id=college.id,
        title="Green Marathon & Walkathon",
        event_type="MARATHON",
        description="5 km student-faculty climate awareness run paired with waste-free hydration stations.",
        location="Campus Athletics Track",
        event_date=now + timedelta(days=12),
        estimated_saving_kg_per_participant=2.0,
        points_reward=40,
        created_by=admin.id,
        status=EventStatus.UPCOMING,
    )
    ev3 = Event(
        community_id=college.id,
        title="East Lawn Native Plantation Drive",
        event_type="PLANTATION",
        description="Completed community sapling drive supporting urban heat cooling and shade along pedestrian walkways.",
        location="East Campus Lawn",
        event_date=now - timedelta(days=7),
        estimated_saving_kg_per_participant=4.2,
        points_reward=60,
        created_by=admin.id,
        status=EventStatus.COMPLETED,
    )
    ev_col = Event(
        community_id=colony.id,
        title="Sunday Energy Audit & Compost Workshop",
        event_type="WORKSHOP",
        description="Hands-on resident session on reducing common-area electricity peaks and segregating wet kitchen waste.",
        location="Sunrise Clubhouse Hall",
        event_date=now + timedelta(days=6),
        estimated_saving_kg_per_participant=3.0,
        points_reward=45,
        created_by=admin.id,
        status=EventStatus.UPCOMING,
    )
    db.add_all([ev1, ev2, ev3, ev_col])
    db.flush()

    db.add_all(
        [
            EventParticipant(event_id=ev1.id, user_id=aarav.id, participation_status="REGISTERED"),
            EventParticipant(event_id=ev1.id, user_id=priya.id, participation_status="REGISTERED"),
            EventParticipant(event_id=ev3.id, user_id=admin.id, participation_status="ATTENDED", points_awarded=60, avoided_co2_kg=4.2),
            EventParticipant(event_id=ev3.id, user_id=aarav.id, participation_status="ATTENDED", points_awarded=60, avoided_co2_kg=4.2),
            EventParticipant(event_id=ev3.id, user_id=priya.id, participation_status="ATTENDED", points_awarded=60, avoided_co2_kg=4.2),
            EventParticipant(event_id=ev_col.id, user_id=meera.id, participation_status="REGISTERED"),
        ]
    )
    db.flush()

    # --- Generate Hybrid AI Recommendations for both communities ---
    college_recs = generate_recommendations(db, college.id)
    colony_recs = generate_recommendations(db, colony.id)

    # Seed verified & completed actions tied to real recommendations
    if college_recs:
        top_rec = college_recs[0]
        top_rec.status = RecommendationStatus.ACCEPTED
        db.add(
            Action(
                recommendation_id=top_rec.id,
                user_id=aarav.id,
                community_id=college.id,
                title=top_rec.title,
                action_status=ActionStatus.VERIFIED,
                estimated_saving_kg=top_rec.estimated_saving_kg,
                verified_saving_kg=18.5,
                points_awarded=60,
                completed_at=now - timedelta(days=4),
                verified_at=now - timedelta(days=3),
                verified_by=admin.id,
                evidence_note="12 shared campus commute legs verified via two-way confirmation log.",
            )
        )
    if len(college_recs) > 2:
        energy_rec = next((r for r in college_recs if r.category == "ELECTRICITY"), college_recs[2])
        energy_rec.status = RecommendationStatus.ACCEPTED
        db.add(
            Action(
                recommendation_id=energy_rec.id,
                user_id=priya.id,
                community_id=college.id,
                title=energy_rec.title,
                action_status=ActionStatus.COMPLETED,
                estimated_saving_kg=energy_rec.estimated_saving_kg,
                verified_saving_kg=0.0,
                points_awarded=0,
                completed_at=now - timedelta(days=1),
                evidence_note="Labs 204–208 power-down checklist completed; awaiting admin verification.",
            )
        )

    if colony_recs:
        col_top = colony_recs[0]
        col_top.status = RecommendationStatus.ACCEPTED
        db.add(
            Action(
                recommendation_id=col_top.id,
                user_id=meera.id,
                community_id=colony.id,
                title=col_top.title,
                action_status=ActionStatus.VERIFIED,
                estimated_saving_kg=col_top.estimated_saving_kg,
                verified_saving_kg=24.0,
                points_awarded=60,
                completed_at=now - timedelta(days=5),
                verified_at=now - timedelta(days=4),
                verified_by=admin.id,
                evidence_note="Tower A/B lobby lights switched to LED timer schedule.",
            )
        )

    # --- Supporting Feature: Reward Coupons (linked to verified eco points) ---
    db.add_all(
        [
            RewardCoupon(
                community_id=college.id,
                title="Campus Cafe Reusable Cup Discount",
                partner="GreenBean Campus Cafe",
                discount_label="20% OFF",
                description="Redeemable with verified eco points earned from carpooling, actions, and events.",
                points_cost=80,
                stock=40,
            ),
            RewardCoupon(
                community_id=college.id,
                title="Hyderabad Metro Rail Pass Cashback",
                partner="HMRL Commuter Club",
                discount_label="₹100 OFF",
                description="Encourages continued shift away from solo petrol commuting across Blue & Red lines.",
                points_cost=120,
                stock=25,
            ),
            RewardCoupon(
                community_id=college.id,
                title="Eco Bookstore Voucher",
                partner="Campus Co-op Store",
                discount_label="15% OFF",
                description="Supporting reward linked to verified leaderboard rankings.",
                points_cost=100,
                stock=30,
            ),
            RewardCoupon(
                community_id=colony.id,
                title="Organic Grocery Basket Coupon",
                partner="Local Harvest Mart",
                discount_label="₹150 OFF",
                description="For residential members reaching verified sustainability milestones.",
                points_cost=90,
                stock=35,
            ),
        ]
    )

    # --- Supporting Resilience Feature: Heat & Heavy-Rain Weather Alerts (Hyderabad Demo) ---
    db.add_all(
        [
            WeatherAlert(
                community_id=college.id,
                alert_type="HEAT",
                severity="MODERATE",
                title="Deccan Afternoon Heat Advisory (Demo Feed)",
                message="Peak temperature forecast near 39°C across Gachibowli & Hitech City between 12:30 PM and 4:00 PM.",
                travel_advice="Shift cycling/walking trips to morning slots or share shaded AC carpools during peak heat.",
                temperature_c=39.0,
                rainfall_mm=0.0,
                source="SIMULATED_RESILIENCE_DEMO",
                is_active=True,
            ),
            WeatherAlert(
                community_id=college.id,
                alert_type="HEAVY_RAIN",
                severity="HIGH",
                title="Evening Heavy-Rain Watch: Hitech–Gachibowli (Demo Feed)",
                message="Expected 32 mm rainfall around 6:00 PM near Biodiversity Junction & Old Mumbai Highway.",
                travel_advice="Prefer Hyderabad Metro Blue Line or covered carpool hubs and confirm alternate departure times early.",
                temperature_c=27.0,
                rainfall_mm=32.0,
                source="SIMULATED_RESILIENCE_DEMO",
                is_active=True,
            ),
            WeatherAlert(
                community_id=colony.id,
                alert_type="HEAVY_RAIN",
                severity="MODERATE",
                title="Kondapur–Kothaguda Waterlogging Notice (Demo Feed)",
                message="Moderate-heavy rain expected near Kondapur Main Road during evening return hours.",
                travel_advice="Coordinate pooled rides from the covered Sunrise Colony Gate hub and allow +15 min buffer.",
                temperature_c=27.5,
                rainfall_mm=21.0,
                source="SIMULATED_RESILIENCE_DEMO",
                is_active=True,
            ),
        ]
    )

    db.commit()
    refresh_impact_records(db, college.id)
    refresh_impact_records(db, colony.id)
