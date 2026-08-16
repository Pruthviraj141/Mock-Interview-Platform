from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.user import UserCreate, UserLogin, TokenResponse
from app.core.auth_provider import get_auth_provider
from app.models.consent import Consent
import hashlib

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/signup", response_model=TokenResponse)
async def signup(request: Request, user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    if not user_in.dpdp_consent:
        raise HTTPException(status_code=400, detail="DPDP consent is required for signup")

    auth_provider = get_auth_provider()
    # Check if user exists
    existing_user = await auth_provider.authenticate_user(db, user_in.email, user_in.password)
    # wait, authenticate_user checks password, we need a custom check if email exists.
    from sqlalchemy.future import select
    from app.models.user import User
    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = await auth_provider.register_user(db, user_in.email, user_in.name, user_in.password)
    
    # Store DPDP consent
    # Mocking policy hash for now
    policy_text = "I consent to data processing for AI Arena..."
    policy_hash = hashlib.sha256(policy_text.encode()).hexdigest()
    
    consent = Consent(
        user_id=user.id,
        consent_version=user_in.consent_version,
        consent_text_hash=policy_hash,
        purpose="general_platform_use",
        ip_address=request.client.host if request.client else None
    )
    db.add(consent)
    await db.commit()

    token = await auth_provider.create_session(user)
    return {"access_token": token, "token_type": "bearer"}


@router.post("/login", response_model=TokenResponse)
async def login(request: Request, user_in: UserLogin, db: AsyncSession = Depends(get_db)):
    auth_provider = get_auth_provider()
    user = await auth_provider.authenticate_user(db, user_in.email, user_in.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    
    token = await auth_provider.create_session(user)
    return {"access_token": token, "token_type": "bearer"}


@router.post("/logout")
async def logout(request: Request):
    # Since we're using simple JWTs, client clears the token. 
    # For a real implementation, we could blacklist the token.
    return {"message": "Logged out successfully"}
