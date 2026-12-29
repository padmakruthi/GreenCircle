import secrets
import string
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user, require_admin, require_membership
from app.database import get_db
from app.models.entities import Community, Membership, MembershipRole, MembershipStatus, User
from app.schemas.schemas import (
    CommunityCreate,
    CommunityJoin,
    CommunityOut,
    MemberOut,
    MemberUpdateRequest,
)

router = APIRouter(prefix="/communities", tags=["Communities"])


def _gen_invite_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "GC-" + "".join(secrets.choice(alphabet) for _ in range(6))


def _serialize_community(c: Community, m: Membership, db: Session) -> CommunityOut:
    count = (
        db.query(Membership)
        .filter(Membership.community_id == c.id, Membership.status == MembershipStatus.ACTIVE)
        .count()
    )
    return CommunityOut(
        id=c.id,
        name=c.name,
        community_type=c.community_type,
        location=c.location,
        description=c.description,
        invite_code=c.invite_code,
        is_demo_data=c.is_demo_data,
        created_at=c.created_at,
        member_role=m.role,
        member_status=m.status,
        eco_points=m.eco_points,
        member_count=count,
    )


@router.post("", response_model=CommunityOut, status_code=status.HTTP_201_CREATED)
def create_community(
    payload: CommunityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    code = (payload.invite_code or _gen_invite_code()).strip().upper()
    if db.query(Community).filter(Community.invite_code == code).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="That invite code is already taken",
        )
    community = Community(
        name=payload.name.strip(),
        community_type=payload.community_type,
        location=payload.location.strip(),
        description=payload.description.strip(),
        invite_code=code,
        is_demo_data=False,
    )
    db.add(community)
    db.flush()

    membership = Membership(
        user_id=current_user.id,
        community_id=community.id,
        role=MembershipRole.ADMIN,
        status=MembershipStatus.ACTIVE,
        eco_points=0,
    )
    db.add(membership)
    db.commit()
    db.refresh(community)
    db.refresh(membership)
    return _serialize_community(community, membership, db)


@router.get("", response_model=List[CommunityOut])
def list_joined_communities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(Community, Membership)
        .join(Membership, Membership.community_id == Community.id)
        .filter(Membership.user_id == current_user.id)
        .order_by(Community.created_at.desc())
        .all()
    )
    return [_serialize_community(c, m, db) for c, m in rows]


@router.post("/join", response_model=CommunityOut)
def join_community(
    payload: CommunityJoin,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    code = payload.invite_code.strip().upper()
    community = db.query(Community).filter(Community.invite_code == code).first()
    if not community:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid community invite code")

    existing = (
        db.query(Membership)
        .filter(Membership.community_id == community.id, Membership.user_id == current_user.id)
        .first()
    )
    if existing:
        return _serialize_community(community, existing, db)

    membership = Membership(
        user_id=current_user.id,
        community_id=community.id,
        role=MembershipRole.MEMBER,
        status=MembershipStatus.ACTIVE,
        consent_ride_sharing=payload.consent_ride_sharing,
        eco_points=0,
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return _serialize_community(community, membership, db)


@router.get("/{community_id}", response_model=CommunityOut)
def get_community(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership = require_membership(community_id, current_user, db, require_active=False)
    community = db.query(Community).filter(Community.id == community_id).first()
    if not community:
        raise HTTPException(status_code=404, detail="Community not found")
    return _serialize_community(community, membership, db)


@router.get("/{community_id}/members", response_model=List[MemberOut])
def list_members(
    community_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_membership(community_id, current_user, db, require_active=True)
    rows = (
        db.query(Membership, User)
        .join(User, User.id == Membership.user_id)
        .filter(Membership.community_id == community_id)
        .order_by(Membership.eco_points.desc())
        .all()
    )
    return [
        MemberOut(
            id=m.id,
            user_id=u.id,
            name=u.name,
            email=u.email,
            role=m.role,
            status=m.status,
            eco_points=m.eco_points,
            consent_ride_sharing=m.consent_ride_sharing,
            joined_at=m.joined_at,
        )
        for m, u in rows
    ]


@router.patch("/{community_id}/members/{membership_id}", response_model=MemberOut)
def update_member(
    community_id: str,
    membership_id: str,
    payload: MemberUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(community_id, current_user, db)
    mem = (
        db.query(Membership)
        .filter(Membership.id == membership_id, Membership.community_id == community_id)
        .first()
    )
    if not mem:
        raise HTTPException(status_code=404, detail="Membership not found")
    if payload.status is not None:
        mem.status = payload.status
    if payload.role is not None:
        mem.role = payload.role
    db.commit()
    db.refresh(mem)
    user = db.query(User).filter(User.id == mem.user_id).first()
    return MemberOut(
        id=mem.id,
        user_id=user.id,
        name=user.name,
        email=user.email,
        role=mem.role,
        status=mem.status,
        eco_points=mem.eco_points,
        consent_ride_sharing=mem.consent_ride_sharing,
        joined_at=mem.joined_at,
    )
