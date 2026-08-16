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
async def export_data(current_user: User = Depends(get_current_user)):
    # Stub for DPDP data export
    return {
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "name": current_user.name,
            "role": current_user.role,
            "created_at": current_user.created_at
        },
        "message": "Full export will include consents, resumes, and interview sessions."
    }

@router.post("/delete-account")
async def delete_account(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # Soft delete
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
    return {"message": "Account scheduled for deletion"}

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
