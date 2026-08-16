from abc import ABC, abstractmethod
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import get_password_hash, verify_password, create_access_token

class AuthProvider(ABC):
    @abstractmethod
    async def register_user(self, db: AsyncSession, email: str, name: str, password: str) -> User:
        pass

    @abstractmethod
    async def authenticate_user(self, db: AsyncSession, email: str, password: str) -> Optional[User]:
        pass

    @abstractmethod
    async def create_session(self, user: User) -> str:
        pass

class JWTAuthProvider(AuthProvider):
    async def register_user(self, db: AsyncSession, email: str, name: str, password: str) -> User:
        # In a real app we'd check if user exists, etc. We'll handle this in the route for clarity.
        user = User(
            email=email,
            name=name,
            password_hash=get_password_hash(password)
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    async def authenticate_user(self, db: AsyncSession, email: str, password: str) -> Optional[User]:
        from sqlalchemy.future import select
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalars().first()
        if not user:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return user

    async def create_session(self, user: User) -> str:
        return create_access_token(subject=user.id)

def get_auth_provider() -> AuthProvider:
    return JWTAuthProvider()
