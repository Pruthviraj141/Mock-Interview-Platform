from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.user import User
from app.api.deps import get_current_user
from app.models.placeholders import InterviewSession
from app.models.interview_turn import InterviewTurn
import uuid
import os
import datetime
from pydantic import BaseModel
import logging
from app.core.ai_gateway import AIGateway
from app.core.security import decrypt_api_key

try:
    import google.auth
    import google.auth.transport.requests
    HAS_GOOGLE_AUTH = True
except ImportError:
    HAS_GOOGLE_AUTH = False

router = APIRouter()
logger = logging.getLogger(__name__)

class SessionCreateRequest(BaseModel):
    company_id: str
    role: str

class TurnCreateRequest(BaseModel):
    speaker: str
    text: str
    started_at: str
    ended_at: str | None = None
    was_interrupted: bool = False

def get_ephemeral_token():
    if not HAS_GOOGLE_AUTH:
        return "mock-ephemeral-token"
    try:
        credentials, project = google.auth.default(scopes=['https://www.googleapis.com/auth/cloud-platform'])
        request = google.auth.transport.requests.Request()
        credentials.refresh(request)
        return credentials.token
    except Exception as e:
        logger.warning(f"Failed to generate GCP OAuth token: {e}. Using mock token.")
        return "mock-ephemeral-token"

@router.post("/session")
async def create_voice_session(
    request: SessionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session_id = str(uuid.uuid4())
    new_session = InterviewSession(
        id=session_id,
        user_id=current_user.id,
        company_id=request.company_id,
        role=request.role,
        status="active"
    )
    db.add(new_session)
    await db.commit()
    
    # Proactive BYOK model check (Phase 7 Addendum)
    if current_user.provider_preference and current_user.provider_model_preference and current_user.provider_model_preference != "default":
        if current_user.encrypted_api_key:
            api_key = decrypt_api_key(current_user.encrypted_api_key)
            gateway = AIGateway(
                user_provider_pref=current_user.provider_preference,
                user_model_pref=current_user.provider_model_preference,
                user_api_key=api_key
            )
            provider = gateway.providers.get(current_user.provider_preference)
            if provider:
                models = await provider.get_available_models()
                if models and current_user.provider_model_preference not in models:
                    raise HTTPException(
                        status_code=400, 
                        detail="Your previously selected model is no longer available. Please select a current one in Settings."
                    )
    
    token = get_ephemeral_token()
    
    return {
        "session_id": session_id,
        "token": token,
        "expires_in": 3600
    }

@router.post("/session/{session_id}/turn")
async def save_turn(
    session_id: str,
    turn: TurnCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    started_at = datetime.datetime.fromisoformat(turn.started_at.replace("Z", "+00:00"))
    ended_at = None
    if turn.ended_at:
        ended_at = datetime.datetime.fromisoformat(turn.ended_at.replace("Z", "+00:00"))
        
    new_turn = InterviewTurn(
        session_id=session_id,
        speaker=turn.speaker,
        text=turn.text,
        started_at=started_at,
        ended_at=ended_at,
        was_interrupted=turn.was_interrupted
    )
    db.add(new_turn)
    await db.commit()
    return {"status": "ok", "turn_id": new_turn.id}
