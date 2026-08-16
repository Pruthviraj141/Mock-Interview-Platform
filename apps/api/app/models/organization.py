from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, JSON, Float
import datetime
import uuid
from app.database import Base
from sqlalchemy.orm import relationship

def generate_uuid():
    return str(uuid.uuid4())

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False)
    type = Column(String, default="college") # college or company
    plan = Column(String, default="free") # free, pro, campus
    seats_purchased = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    users = relationship("User", back_populates="organization")
    memberships = relationship("Membership", back_populates="organization")

class CollegeInvitation(Base):
    __tablename__ = "college_invitations"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    org_id = Column(String, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    email = Column(String, index=True, nullable=False)
    invited_by_user_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String, default="pending") # pending, accepted, expired
    invited_at = Column(DateTime, default=datetime.datetime.utcnow)
    accepted_at = Column(DateTime, nullable=True)

class CohortAnalyticsCache(Base):
    __tablename__ = "cohort_analytics_cache"
    
    org_id = Column(String, ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True)
    average_readiness = Column(Float, nullable=True)
    
    # JSON structure: {"<40%": count, "40-70%": count, "70%+": count}
    readiness_distribution = Column(JSON, default=dict)
    
    # JSON structure: {company_id: average_readiness}
    per_company_averages = Column(JSON, default=dict)
    
    # JSON structure: {topic: occurrence_count}
    weak_area_frequencies = Column(JSON, default=dict)
    
    active_student_count = Column(Integer, default=0)
    total_roster_size = Column(Integer, default=0)
    
    computed_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
