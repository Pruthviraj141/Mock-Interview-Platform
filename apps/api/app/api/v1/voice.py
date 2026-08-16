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
