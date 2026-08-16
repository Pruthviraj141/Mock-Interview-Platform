from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_, func
from app.database import get_db
from app.models.user import User, Membership
from app.models.organization import Organization, CollegeInvitation
from app.models.consent import Consent
from app.api.deps import get_current_user, require_role
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import datetime
from app.services.evaluation.cohort_analytics import get_or_recompute_cohort_analytics

router = APIRouter(prefix="/college", tags=["college"])

class InviteRequest(BaseModel):
    emails: List[EmailStr]

@router.post("/invites")
async def invite_students(req: InviteRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_role(["college_admin", "super_admin"]))):
    if not current_user.org_id:
        raise HTTPException(status_code=400, detail="User does not belong to an organization")
        
    # Get organization seats
    res = await db.execute(select(Organization).filter(Organization.id == current_user.org_id))
    org = res.scalars().first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
        
    # Get current active students + pending/accepted invites
    res_invites = await db.execute(
        select(func.count(CollegeInvitation.id)).filter(
            CollegeInvitation.org_id == org.id,
            CollegeInvitation.status.in_(["pending", "accepted"])
        )
    )
    current_invites_count = res_invites.scalar() or 0
    
    if current_invites_count + len(req.emails) > org.seats_purchased:
        raise HTTPException(status_code=400, detail=f"Seat limit exceeded. You have {org.seats_purchased - current_invites_count} seats remaining, but tried to invite {len(req.emails)} students.")
        
    invited = []
    for email in req.emails:
        # Check if invite already exists
        res_existing = await db.execute(select(CollegeInvitation).filter(
            CollegeInvitation.org_id == org.id,
            CollegeInvitation.email == email
        ))
        if not res_existing.scalars().first():
            invite = CollegeInvitation(
                org_id=org.id,
                email=email,
                invited_by_user_id=current_user.id
            )
            db.add(invite)
            invited.append(email)
            
    await db.commit()
    return {"message": f"Successfully invited {len(invited)} students.", "invited": invited}

@router.get("/dashboard")
async def get_dashboard(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_role(["college_admin", "super_admin"]))):
    if not current_user.org_id:
        raise HTTPException(status_code=400, detail="User does not belong to an organization")
        
    cache = await get_or_recompute_cohort_analytics(db, current_user.org_id, debounce_hours=1)
    
    res = await db.execute(select(Organization).filter(Organization.id == current_user.org_id))
    org = res.scalars().first()
    
    # Leaderboards (Opt-in only)
    # We join Membership, User, and StudentReadinessCache
    from app.models.analytics import StudentReadinessCache
    res_leaderboard = await db.execute(
        select(User.name, StudentReadinessCache.overall_readiness, StudentReadinessCache.streak_days)
        .join(Membership, Membership.user_id == User.id)
        .join(StudentReadinessCache, StudentReadinessCache.user_id == User.id)
        .filter(
            Membership.org_id == current_user.org_id,
            User.opt_in_leaderboard == True
        )
    )
    opted_in = res_leaderboard.all()
    
    leaderboard_readiness = sorted([{"name": r.name, "score": r.overall_readiness} for r in opted_in if r.overall_readiness is not None], key=lambda x: x["score"], reverse=True)[:10]
    leaderboard_streak = sorted([{"name": r.name, "score": r.streak_days} for r in opted_in], key=lambda x: x["score"], reverse=True)[:10]
    
    return {
        "cohort_analytics": {
            "average_readiness": cache.average_readiness,
            "readiness_distribution": cache.readiness_distribution,
            "per_company_averages": cache.per_company_averages,
            "weak_area_frequencies": cache.weak_area_frequencies,
            "active_student_count": cache.active_student_count,
            "total_roster_size": cache.total_roster_size,
            "last_computed_at": cache.computed_at.isoformat() if cache.computed_at else None
        },
        "seats": {
            "purchased": org.seats_purchased if org else 0,
            "used": cache.total_roster_size
        },
        "leaderboards": {
            "highest_readiness": leaderboard_readiness,
            "highest_streak": leaderboard_streak
        }
    }

@router.get("/students")
async def get_students(db: AsyncSession = Depends(get_db), current_user: User = Depends(require_role(["college_admin", "super_admin"]))):
    if not current_user.org_id:
        raise HTTPException(status_code=400, detail="User does not belong to an organization")
        
    res = await db.execute(
        select(User.id, User.name, User.email, Consent.id.label("consent_id"))
        .join(Membership, Membership.user_id == User.id)
        .outerjoin(Consent, and_(Consent.user_id == User.id, Consent.purpose == "institutional_data_sharing"))
        .filter(Membership.org_id == current_user.org_id, Membership.role_within_org == "member")
    )
    
    students = []
    for row in res.all():
        students.append({
            "id": row.id,
            "name": row.name,
            "email": row.email,
            "has_consent": row.consent_id is not None
        })
        
    return {"students": students}

@router.get("/students/{student_id}/drilldown")
async def get_student_drilldown(student_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(require_role(["college_admin", "super_admin"]))):
    if not current_user.org_id:
        raise HTTPException(status_code=400, detail="User does not belong to an organization")
        
    # Verify membership
    res_mem = await db.execute(select(Membership).filter(Membership.user_id == student_id, Membership.org_id == current_user.org_id))
    if not res_mem.scalars().first():
        raise HTTPException(status_code=404, detail="Student not found in this organization")
        
    # CHECK CONSENT (CRITICAL BOUNDARY)
    res_consent = await db.execute(select(Consent).filter(Consent.user_id == student_id, Consent.purpose == "institutional_data_sharing"))
    if not res_consent.scalars().first():
        raise HTTPException(status_code=403, detail="Student has not granted consent to share individual data with the institution")
        
    # Return Phase 9 Analytics
    from app.models.analytics import StudentReadinessCache
    res = await db.execute(select(StudentReadinessCache).filter(StudentReadinessCache.user_id == student_id))
    cache = res.scalars().first()
    
    if not cache:
        return {"data": None}
        
    return {
        "overall_readiness": cache.overall_readiness,
        "overall_confidence": cache.overall_confidence,
        "per_company": cache.per_company,
        "weak_areas": cache.weak_areas,
        "recommended_today": cache.recommended_today,
        "streak_days": cache.streak_days,
        "last_computed_at": cache.last_computed_at.isoformat() if cache.last_computed_at else None
    }
