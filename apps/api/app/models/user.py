import uuid
import datetime
from sqlalchemy import Column, String, ForeignKey, DateTime, Boolean, Enum, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum
from app.database import Base

class RoleEnum(str, enum.Enum):
    student = "student"
    college_admin = "college_admin"
    super_admin = "super_admin"

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    password_hash = Column(String, nullable=True) # nullable for social auth
    role = Column(String, default=RoleEnum.student.value)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    auth_provider_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    status = Column(String, default="active")
    opt_in_leaderboard = Column(Boolean, default=False)
    
    # Phase 7: AI Provider Gateway & BYOK
    provider_preference = Column(String, nullable=True) # e.g. "openai", "groq" (if None, use automatic free tier)
    provider_model_preference = Column(String, nullable=True) # e.g. "gpt-4o"
    encrypted_api_key = Column(String, nullable=True)
    
    usage_allowance = Column(Integer, default=50000) # Basic token allowance for free tier
    usage_consumed = Column(Integer, default=0)

    memberships = relationship("Membership", back_populates="user")
    organization = relationship("Organization", back_populates="users")

class Membership(Base):
    __tablename__ = "memberships"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    org_id = Column(String, ForeignKey("organizations.id"), nullable=False)
    role_within_org = Column(String, default="member")
    joined_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="memberships")
    organization = relationship("Organization", back_populates="memberships")
