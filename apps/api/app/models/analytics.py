from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, JSON
import datetime
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class UserTargetCompany(Base):
    __tablename__ = "user_target_companies"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    company_id = Column(String, nullable=False) # e.g. "google" or a DB reference
    added_at = Column(DateTime, default=datetime.datetime.utcnow)

class StudentReadinessCache(Base):
    __tablename__ = "student_readiness_cache"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Can be null if 0 sessions
    overall_readiness = Column(Float, nullable=True)
    # "low" (1-2), "medium" (3-5), "high" (6+) or None if 0
    overall_confidence = Column(String, nullable=True)
    
    # [{company_id, readiness, confidence, sessions_counted, last_session_at}]
    per_company = Column(JSON, default=list)
    
    # [{topic, current_score, trend ("improving"|"flat"|"declining"|"insufficient_data"), sessions_counted}]
    weak_areas = Column(JSON, default=list)
    
    # {type, target, reason}
    recommended_today = Column(JSON, nullable=True)
    
    streak_days = Column(Integer, default=0)
    last_computed_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
