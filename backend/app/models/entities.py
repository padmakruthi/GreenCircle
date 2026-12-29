import enum
import uuid
from datetime import datetime, date, timezone
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


# --- Enums matching the GreenCircle blueprint ---

class CommunityType(str, enum.Enum):
    COLLEGE = "COLLEGE"
    RESIDENTIAL = "RESIDENTIAL"


class MembershipRole(str, enum.Enum):
    ADMIN = "ADMIN"
    MEMBER = "MEMBER"


class MembershipStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"


class ActivityCategory(str, enum.Enum):
    TRANSPORT = "TRANSPORT"
    ELECTRICITY = "ELECTRICITY"
    WATER = "WATER"
    WASTE = "WASTE"


class RecommendationStatus(str, enum.Enum):
    NEW = "NEW"
    ACCEPTED = "ACCEPTED"
    DISMISSED = "DISMISSED"


class ActionStatus(str, enum.Enum):
    PLANNED = "PLANNED"
    COMPLETED = "COMPLETED"
    VERIFIED = "VERIFIED"


class RideStatus(str, enum.Enum):
    OPEN = "OPEN"
    FULL = "FULL"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class RideRequestStatus(str, enum.Enum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"


class EventStatus(str, enum.Enum):
    UPCOMING = "UPCOMING"
    COMPLETED = "COMPLETED"


# --- 11 Core Tables ---

class User(Base):
    """1. users - Stores user account information."""
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    memberships = relationship("Membership", back_populates="user", cascade="all, delete-orphan")


class Community(Base):
    """2. communities - Supports both COLLEGE and RESIDENTIAL communities."""
    __tablename__ = "communities"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(160), nullable=False)
    community_type = Column(Enum(CommunityType), nullable=False)
    location = Column(String(200), nullable=False)
    description = Column(Text, default="")
    invite_code = Column(String(32), unique=True, index=True, nullable=False)
    is_demo_data = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    memberships = relationship("Membership", back_populates="community", cascade="all, delete-orphan")


class Membership(Base):
    """3. memberships - Connects users to communities and defines per-community RBAC."""
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("user_id", "community_id", name="uq_user_community"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(Enum(MembershipRole), default=MembershipRole.MEMBER, nullable=False)
    status = Column(Enum(MembershipStatus), default=MembershipStatus.ACTIVE, nullable=False)
    eco_points = Column(Integer, default=0, nullable=False)
    consent_ride_sharing = Column(Boolean, default=True, nullable=False)
    joined_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    user = relationship("User", back_populates="memberships")
    community = relationship("Community", back_populates="memberships")


class CarbonFactor(Base):
    """Reference table for documented emission factors (production consideration)."""
    __tablename__ = "carbon_factors"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    category = Column(Enum(ActivityCategory), nullable=False, index=True)
    subtype = Column(String(64), nullable=False, index=True)
    label = Column(String(120), nullable=False)
    unit = Column(String(32), nullable=False)
    factor_kg_per_unit = Column(Float, nullable=False)
    source = Column(String(200), nullable=False)
    version = Column(String(32), nullable=False)
    notes = Column(Text, default="")
    is_active = Column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("category", "subtype", "version", name="uq_factor_cat_sub_ver"),)


class Activity(Base):
    """4. activities - Stores carbon-emitting activity logs with immutable factor snapshots."""
    __tablename__ = "activities"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(Enum(ActivityCategory), nullable=False, index=True)
    subtype = Column(String(64), nullable=False, default="default")
    activity_value = Column(Float, nullable=False)
    unit = Column(String(32), nullable=False)
    # Factor snapshot stored at submission time so history is never silently recalculated
    emission_factor = Column(Float, nullable=False)
    factor_source = Column(String(200), nullable=False)
    factor_version = Column(String(32), nullable=False)
    emissions_kg = Column(Float, nullable=False)
    data_quality = Column(String(32), default="ESTIMATED", nullable=False)  # MEASURED / ESTIMATED / SIMULATED
    is_baseline = Column(Boolean, default=False, nullable=False)
    note = Column(Text, default="")
    activity_date = Column(Date, default=date.today, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Recommendation(Base):
    """5. recommendations - Hybrid AI/rule-based suggestions with transparent scoring breakdown."""
    __tablename__ = "recommendations"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(32), nullable=False)
    title = Column(String(200), nullable=False)
    problem_statement = Column(Text, nullable=False)
    description = Column(Text, nullable=False)
    suggested_next_action = Column(Text, default="")
    # Score formula: S = 0.4*I + 0.3*F + 0.2*P + 0.1*C (normalized 0-100)
    impact_score = Column(Float, nullable=False, default=0.0)
    feasibility_score = Column(Float, nullable=False, default=0.0)
    participation_score = Column(Float, nullable=False, default=0.0)
    confidence_score = Column(Float, nullable=False, default=0.0)
    priority_score = Column(Float, nullable=False, default=0.0)
    estimated_saving_kg = Column(Float, nullable=False, default=0.0)
    status = Column(Enum(RecommendationStatus), default=RecommendationStatus.NEW, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Action(Base):
    """6. actions - Tracks implementation and admin verification of recommendations."""
    __tablename__ = "actions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    recommendation_id = Column(String(36), ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    action_status = Column(Enum(ActionStatus), default=ActionStatus.PLANNED, nullable=False)
    estimated_saving_kg = Column(Float, default=0.0, nullable=False)
    verified_saving_kg = Column(Float, default=0.0, nullable=False)
    points_awarded = Column(Integer, default=0, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    verified_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    evidence_note = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Ride(Base):
    """7. rides - Carpool offers at hub/neighborhood level (never precise home addresses)."""
    __tablename__ = "rides"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    driver_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    origin = Column(String(160), nullable=False)
    origin_lat = Column(Float, nullable=True)
    origin_lng = Column(Float, nullable=True)
    destination = Column(String(160), nullable=False)
    dest_lat = Column(Float, nullable=True)
    dest_lng = Column(Float, nullable=True)
    departure_time = Column(DateTime(timezone=True), nullable=False)
    available_seats = Column(Integer, nullable=False, default=1)
    total_seats = Column(Integer, nullable=False, default=1)
    vehicle_type = Column(String(64), default="Petrol Car", nullable=False)
    distance_km = Column(Float, nullable=False)
    is_recurring = Column(Boolean, default=False, nullable=False)
    # Two-way confirmation (new supporting/improved feature)
    driver_confirmed = Column(Boolean, default=False, nullable=False)
    driver_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    avoided_co2_kg = Column(Float, default=0.0, nullable=False)
    points_awarded = Column(Boolean, default=False, nullable=False)
    status = Column(Enum(RideStatus), default=RideStatus.OPEN, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class RideRequest(Base):
    """8. ride_requests - Passengers requesting seats + passenger-side trip confirmation."""
    __tablename__ = "ride_requests"
    __table_args__ = (UniqueConstraint("ride_id", "passenger_id", name="uq_ride_passenger"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    ride_id = Column(String(36), ForeignKey("rides.id", ondelete="CASCADE"), nullable=False, index=True)
    passenger_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    pickup_hub = Column(String(160), default="")
    pickup_lat = Column(Float, nullable=True)
    pickup_lng = Column(Float, nullable=True)
    preferred_time = Column(DateTime(timezone=True), nullable=True)
    status = Column(Enum(RideRequestStatus), default=RideRequestStatus.PENDING, nullable=False)
    # Two-way confirmation: rider must also confirm the completed trip before points unlock
    passenger_confirmed = Column(Boolean, default=False, nullable=False)
    passenger_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class Event(Base):
    """9. events - Community campaigns, challenges, marathons, no-vehicle days."""
    __tablename__ = "events"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(180), nullable=False)
    event_type = Column(String(64), nullable=False)  # MARATHON / PLANTATION / NO_VEHICLE_DAY / ENERGY_AUDIT / WORKSHOP
    description = Column(Text, default="")
    location = Column(String(180), default="")
    event_date = Column(DateTime(timezone=True), nullable=False)
    estimated_saving_kg_per_participant = Column(Float, default=2.5, nullable=False)
    points_reward = Column(Integer, default=40, nullable=False)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(EventStatus), default=EventStatus.UPCOMING, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class EventParticipant(Base):
    """10. event_participants - Tracks registrations and verified attendance."""
    __tablename__ = "event_participants"
    __table_args__ = (UniqueConstraint("event_id", "user_id", name="uq_event_user"),)

    id = Column(String(36), primary_key=True, default=gen_uuid)
    event_id = Column(String(36), ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    participation_status = Column(String(32), default="REGISTERED", nullable=False)  # REGISTERED / ATTENDED
    points_awarded = Column(Integer, default=0, nullable=False)
    avoided_co2_kg = Column(Float, default=0.0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class ImpactRecord(Base):
    """11. impact_records - Stores community-level baseline, current, and avoided CO2e."""
    __tablename__ = "impact_records"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(32), nullable=False)
    baseline_kg = Column(Float, nullable=False, default=0.0)
    current_kg = Column(Float, nullable=False, default=0.0)
    avoided_kg = Column(Float, nullable=False, default=0.0)
    period_start = Column(Date, nullable=False)
    period_end = Column(Date, nullable=False)
    methodology_version = Column(String(64), default="GC-METHOD-v1.0", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


# --- Supporting / Roadmap Feature Tables (clearly separated from core innovation) ---

class RewardCoupon(Base):
    """Supporting feature: Reward coupons unlocked by verified eco points."""
    __tablename__ = "reward_coupons"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    partner = Column(String(120), nullable=False)
    discount_label = Column(String(80), nullable=False)
    description = Column(Text, default="")
    points_cost = Column(Integer, nullable=False)
    stock = Column(Integer, default=50, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class CouponRedemption(Base):
    """Tracks coupon redemptions against verified eco points."""
    __tablename__ = "coupon_redemptions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    coupon_id = Column(String(36), ForeignKey("reward_coupons.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    points_spent = Column(Integer, nullable=False)
    voucher_code = Column(String(32), unique=True, nullable=False)
    redeemed_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)


class WeatherAlert(Base):
    """Supporting resilience feature: Heat and heavy-rain travel advisories."""
    __tablename__ = "weather_alerts"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    community_id = Column(String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True)
    alert_type = Column(String(32), nullable=False)  # HEAT / HEAVY_RAIN / CLEAR
    severity = Column(String(32), nullable=False)  # INFO / MODERATE / HIGH
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    travel_advice = Column(Text, nullable=False)
    temperature_c = Column(Float, nullable=True)
    rainfall_mm = Column(Float, nullable=True)
    source = Column(String(120), default="SIMULATED_ADVISORY_DEMO", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
