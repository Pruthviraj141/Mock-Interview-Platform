from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.api.deps import get_current_user
from app.schemas.user import UserResponse
from app.models.consent import Consent
from app.schemas.other import ConsentCreate
import hashlib
from typing import List

router = APIRouter(prefix="/me", tags=["me"])

@router.get("", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.get("/data-export")
async def export_data(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models.resume import Resume
    from sqlalchemy import select
    
    result = await db.execute(select(Resume).where(Resume.user_id == current_user.id))
    resumes = result.scalars().all()
    resume_data = [{"id": r.id, "status": r.status, "uploaded_at": r.uploaded_at} for r in resumes]

    return {
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "role": current_user.role,
            "created_at": current_user.created_at
        },
        "resumes": resume_data,
        "message": "Full export includes user info and resumes."
    }

@router.post("/delete-account")
async def delete_account(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models.resume import Resume
    from app.core.qdrant import get_qdrant_client
    from qdrant_client.models import Filter, FieldCondition, MatchValue
    from sqlalchemy import select
    import os
    
    # Cascade delete resumes
    result = await db.execute(select(Resume).where(Resume.user_id == current_user.id))
    resumes = result.scalars().all()
    qclient = get_qdrant_client()
    
    for resume in resumes:
        # Delete file
        if os.path.exists(resume.file_url):
            try:
                os.remove(resume.file_url)
            except Exception as e:
                pass
        
        # Delete from Qdrant
        try:
            qclient.delete(
                collection_name="resume_chunks",
                points_selector=Filter(
                    must=[FieldCondition(key="resume_id", match=MatchValue(value=str(resume.id)))]
                )
            )
        except Exception:
            pass
            
        await db.delete(resume)
    
    # Phase 9: Cascade delete analytics
    from app.models.analytics import StudentReadinessCache, UserTargetCompany
    await db.execute(UserTargetCompany.__table__.delete().where(UserTargetCompany.user_id == current_user.id))
    await db.execute(StudentReadinessCache.__table__.delete().where(StudentReadinessCache.user_id == current_user.id))
    
    # Soft delete user
    current_user.status = "deleted"
    
    from app.models.audit_log import AuditLog
    import json
    log = AuditLog(
        actor_user_id=current_user.id,
        action="delete_account",
        target_type="user",
        target_id=current_user.id,
        metadata_json=json.dumps({"reason": "user_requested"})
    )
    db.add(log)
    await db.commit()
    return {"message": "Account scheduled for deletion and resume data cleared."}

consents_router = APIRouter(prefix="/consents", tags=["consents"])

@router.post("")
async def create_consent(request: Request, consent_in: ConsentCreate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    consent = Consent(
        user_id=current_user.id,
        consent_version=consent_in.consent_version,
        consent_text_hash=consent_in.consent_text_hash,
        purpose=consent_in.purpose,
        ip_address=request.client.host if request.client else None
    )
    db.add(consent)
    await db.commit()
    return {"message": "Consent recorded"}

@consents_router.delete("/{purpose}")
async def revoke_consent(purpose: str, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from sqlalchemy import delete
    await db.execute(
        delete(Consent).where(
            Consent.user_id == current_user.id,
            Consent.purpose == purpose
        )
    )
    await db.commit()
    return {"status": "ok"}

@router.get("/settings/privacy")
async def get_privacy_settings(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from sqlalchemy import select
    res = await db.execute(
        select(Consent).filter(
            Consent.user_id == current_user.id,
            Consent.purpose == "institutional_data_sharing"
        )
    )
    has_consent = res.scalars().first() is not None
    return {
        "opt_in_leaderboard": current_user.opt_in_leaderboard,
        "institutional_data_sharing": has_consent
    }

from pydantic import BaseModel
class UserSettingsUpdate(BaseModel):
    opt_in_leaderboard: bool

@router.put("/settings")
async def update_settings(settings: UserSettingsUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    current_user.opt_in_leaderboard = settings.opt_in_leaderboard
    await db.commit()
    return {"status": "ok"}


from app.schemas.other import ProviderSettingsUpdate, ProviderSettingsResponse
from app.core.security import encrypt_api_key
from app.core.ai_gateway import AIGateway
from fastapi import HTTPException

@router.get("/settings/provider", response_model=ProviderSettingsResponse)
async def get_provider_settings(current_user: User = Depends(get_current_user)):
    return {
        "provider_preference": current_user.provider_preference,
        "provider_model_preference": current_user.provider_model_preference,
        "has_api_key": bool(current_user.encrypted_api_key),
        "usage_allowance": current_user.usage_allowance,
        "usage_consumed": current_user.usage_consumed
    }

@router.put("/settings/provider", response_model=ProviderSettingsResponse)
async def update_provider_settings(settings: ProviderSettingsUpdate, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # If they are changing provider/key, validate the key
    if settings.api_key:
        if not settings.provider_preference:
            raise HTTPException(status_code=400, detail="Must select a provider when providing an API key")
            
        gateway = AIGateway(user_provider_pref=settings.provider_preference, user_api_key=settings.api_key)
        provider = gateway.providers.get(settings.provider_preference)
        if not provider:
            raise HTTPException(status_code=400, detail="Invalid provider")
            
        # Validate key by running a health check
        is_healthy = await provider.check_health()
        if not is_healthy:
            raise HTTPException(status_code=400, detail="Invalid API key or provider is unavailable")
            
        current_user.encrypted_api_key = encrypt_api_key(settings.api_key)
    
    if settings.provider_preference is not None:
        if settings.provider_preference == "automatic":
            current_user.provider_preference = None
            current_user.encrypted_api_key = None
        else:
            current_user.provider_preference = settings.provider_preference
            
    if settings.provider_model_preference is not None:
        current_user.provider_model_preference = settings.provider_model_preference
        
    await db.commit()
    
    return {
        "provider_preference": current_user.provider_preference,
        "provider_model_preference": current_user.provider_model_preference,
        "has_api_key": bool(current_user.encrypted_api_key),
        "usage_allowance": current_user.usage_allowance,
        "usage_consumed": current_user.usage_consumed
    }

@router.get("/settings/models/{provider}")
async def get_provider_models(provider: str, current_user: User = Depends(get_current_user)):
    from app.core.security import decrypt_api_key
    
    api_key = None
    if current_user.provider_preference == provider and current_user.encrypted_api_key:
        api_key = decrypt_api_key(current_user.encrypted_api_key)
        
    gateway = AIGateway(user_provider_pref=provider, user_api_key=api_key)
    provider_inst = gateway.providers.get(provider)
    if not provider_inst:
        raise HTTPException(status_code=400, detail="Invalid provider")
        
    models = await provider_inst.get_available_models()
    return {"models": models}

from pydantic import BaseModel

class AddCompanyRequest(BaseModel):
    company_id: str

@router.get("/dashboard")
async def get_dashboard(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models.analytics import StudentReadinessCache
    from sqlalchemy import select
    
    res = await db.execute(select(StudentReadinessCache).filter(StudentReadinessCache.user_id == current_user.id))
    cache = res.scalars().first()
    
    if not cache:
        return {
            "overall_readiness": None,
            "overall_confidence": None,
            "per_company": [],
            "weak_areas": [],
            "recommended_today": None,
            "streak_days": 0
        }
        
    return {
        "overall_readiness": cache.overall_readiness,
        "overall_confidence": cache.overall_confidence,
        "per_company": cache.per_company,
        "weak_areas": cache.weak_areas,
        "recommended_today": cache.recommended_today,
        "streak_days": cache.streak_days,
        "last_computed_at": cache.last_computed_at.isoformat() if cache.last_computed_at else None
    }

@router.post("/companies")
async def add_target_company(req: AddCompanyRequest, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models.analytics import UserTargetCompany
    from sqlalchemy import select
    
    # Check if already exists
    res = await db.execute(
        select(UserTargetCompany).filter(
            UserTargetCompany.user_id == current_user.id,
            UserTargetCompany.company_id == req.company_id
        )
    )
    if not res.scalars().first():
        new_comp = UserTargetCompany(user_id=current_user.id, company_id=req.company_id)
        db.add(new_comp)
        await db.commit()
        
        # Trigger recompute
        from app.services.evaluation.analytics import recompute_student_readiness
        await recompute_student_readiness(db, current_user.id)
        
    return {"status": "ok"}

@router.get("/history")
async def get_history(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.models.placeholders import InterviewSession
    from app.models.evaluation import InterviewEvaluation
    from sqlalchemy import select
    
    res = await db.execute(
        select(InterviewSession, InterviewEvaluation)
        .outerjoin(InterviewEvaluation, InterviewSession.id == InterviewEvaluation.session_id)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.created_at.desc())
    )
    
    records = res.all()
    history = []
    
    for session, evaluation in records:
        history.append({
            "session_id": session.id,
            "company_id": session.company_id,
            "role": session.role,
            "status": session.status,
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "overall_score": evaluation.overall_score if evaluation else None,
            "completeness": evaluation.completeness if evaluation else None
        })
        
    return {"history": history}
