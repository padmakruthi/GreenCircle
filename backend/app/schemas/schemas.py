from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator
from app.models.entities import (
    ActionStatus,
    ActivityCategory,
    CommunityType,
    EventStatus,
    MembershipRole,
    MembershipStatus,
    RecommendationStatus,
    RideRequestStatus,
    RideStatus,
)


# --- Auth ---

class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Please provide a valid email address")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Communities & Memberships ---

class CommunityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    community_type: CommunityType
    location: str = Field(min_length=2, max_length=200)
    description: str = ""
    invite_code: Optional[str] = Field(default=None, max_length=32)


class CommunityJoin(BaseModel):
    invite_code: str = Field(min_length=3, max_length=32)
    consent_ride_sharing: bool = True


class CommunityOut(BaseModel):
    id: str
    name: str
    community_type: CommunityType
    location: str
    description: str
    invite_code: str
    is_demo_data: bool
    created_at: datetime
    member_role: Optional[MembershipRole] = None
    member_status: Optional[MembershipStatus] = None
    eco_points: Optional[int] = None
    member_count: Optional[int] = None

    model_config = {"from_attributes": True}


class MemberOut(BaseModel):
    id: str
    user_id: str
    name: str
    email: str
    role: MembershipRole
    status: MembershipStatus
    eco_points: int
    consent_ride_sharing: bool
    joined_at: datetime


class MemberUpdateRequest(BaseModel):
    status: Optional[MembershipStatus] = None
    role: Optional[MembershipRole] = None


# --- Carbon Factors & Activities ---

class CarbonFactorOut(BaseModel):
    id: str
    category: ActivityCategory
    subtype: str
    label: str
    unit: str
    factor_kg_per_unit: float
    source: str
    version: str
    notes: str

    model_config = {"from_attributes": True}


class ActivityCreate(BaseModel):
    community_id: str
    category: ActivityCategory
    subtype: str = "default"
    activity_value: float = Field(gt=0)
    activity_date: Optional[date] = None
    data_quality: str = "ESTIMATED"
    is_baseline: bool = False
    note: str = ""


class ActivityOut(BaseModel):
    id: str
    community_id: str
    user_id: str
    user_name: Optional[str] = None
    category: ActivityCategory
    subtype: str
    activity_value: float
    unit: str
    emission_factor: float
    factor_source: str
    factor_version: str
    emissions_kg: float
    data_quality: str
    is_baseline: bool
    note: str
    activity_date: date
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Recommendations & Actions ---

class RecommendationOut(BaseModel):
    id: str
    community_id: str
    category: str
    title: str
    problem_statement: str
    description: str
    suggested_next_action: str
    impact_score: float
    feasibility_score: float
    participation_score: float
    confidence_score: float
    priority_score: float
    estimated_saving_kg: float
    status: RecommendationStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class RecommendationStatusUpdate(BaseModel):
    status: RecommendationStatus


class ActionCreate(BaseModel):
    evidence_note: str = ""


class ActionCompleteRequest(BaseModel):
    evidence_note: str = ""


class ActionVerifyRequest(BaseModel):
    verified_saving_kg: Optional[float] = Field(default=None, ge=0)
    points_awarded: Optional[int] = Field(default=None, ge=0)
    evidence_note: Optional[str] = None


class ActionOut(BaseModel):
    id: str
    recommendation_id: str
    user_id: str
    user_name: Optional[str] = None
    community_id: str
    title: str
    action_status: ActionStatus
    estimated_saving_kg: float
    verified_saving_kg: float
    points_awarded: int
    completed_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
    evidence_note: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Carpool & Two-Way Confirmation ---

class RideCreate(BaseModel):
    community_id: str
    origin: str = Field(min_length=2, max_length=160)
    origin_lat: Optional[float] = None
    origin_lng: Optional[float] = None
    destination: str = Field(min_length=2, max_length=160)
    dest_lat: Optional[float] = None
    dest_lng: Optional[float] = None
    departure_time: datetime
    available_seats: int = Field(ge=1, le=8)
    vehicle_type: str = "Petrol Car"
    distance_km: float = Field(gt=0, le=500)
    is_recurring: bool = False


class RideRequestCreate(BaseModel):
    pickup_hub: str = ""
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    preferred_time: Optional[datetime] = None


class RideRequestUpdate(BaseModel):
    status: RideRequestStatus


class RideRequestOut(BaseModel):
    id: str
    ride_id: str
    passenger_id: str
    passenger_name: Optional[str] = None
    pickup_hub: str
    pickup_lat: Optional[float] = None
    pickup_lng: Optional[float] = None
    preferred_time: Optional[datetime] = None
    status: RideRequestStatus
    passenger_confirmed: bool
    passenger_confirmed_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class RideOut(BaseModel):
    id: str
    community_id: str
    driver_id: str
    driver_name: Optional[str] = None
    origin: str
    origin_lat: Optional[float] = None
    origin_lng: Optional[float] = None
    destination: str
    dest_lat: Optional[float] = None
    dest_lng: Optional[float] = None
    departure_time: datetime
    available_seats: int
    total_seats: int
    vehicle_type: str
    distance_km: float
    is_recurring: bool
    driver_confirmed: bool
    driver_confirmed_at: Optional[datetime] = None
    avoided_co2_kg: float
    points_awarded: bool
    status: RideStatus
    match_score: Optional[float] = None
    match_reasons: Optional[List[str]] = None
    requests: List[RideRequestOut] = []
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Events & Leaderboard ---

class EventCreate(BaseModel):
    community_id: str
    title: str = Field(min_length=3, max_length=180)
    event_type: str = Field(min_length=2, max_length=64)
    description: str = ""
    location: str = ""
    event_date: datetime
    estimated_saving_kg_per_participant: float = Field(default=2.5, ge=0)
    points_reward: int = Field(default=40, ge=0)


class EventAttendanceRequest(BaseModel):
    user_id: Optional[str] = None


class EventOut(BaseModel):
    id: str
    community_id: str
    title: str
    event_type: str
    description: str
    location: str
    event_date: datetime
    estimated_saving_kg_per_participant: float
    points_reward: int
    status: EventStatus
    registered_count: int = 0
    attended_count: int = 0
    user_status: Optional[str] = None
    participants: List[Dict[str, Any]] = []
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Supporting Features: Rewards & Weather Alerts ---

class RewardCouponCreate(BaseModel):
    community_id: str
    title: str = Field(min_length=3, max_length=160)
    partner: str = Field(min_length=2, max_length=120)
    discount_label: str = Field(min_length=2, max_length=80)
    description: str = ""
    points_cost: int = Field(ge=1)
    stock: int = Field(default=50, ge=1)


class RewardCouponOut(BaseModel):
    id: str
    community_id: str
    title: str
    partner: str
    discount_label: str
    description: str
    points_cost: int
    stock: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class WeatherAlertCreate(BaseModel):
    community_id: str
    alert_type: str
    severity: str
    title: str
    message: str
    travel_advice: str
    temperature_c: Optional[float] = None
    rainfall_mm: Optional[float] = None


class WeatherAlertOut(BaseModel):
    id: str
    community_id: str
    alert_type: str
    severity: str
    title: str
    message: str
    travel_advice: str
    temperature_c: Optional[float] = None
    rainfall_mm: Optional[float] = None
    source: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
