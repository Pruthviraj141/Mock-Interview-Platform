import uuid
import datetime
from sqlalchemy import Column, String, Integer, DateTime, JSON
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class InterviewEvaluation(Base):
    __tablename__ = "interview_evaluations"

    id = Column(String, primary_key=True, default=generate_uuid)
    session_id = Column(String, unique=True, nullable=False, index=True)
    
    overall_score = Column(Integer, nullable=False)
    dimensions = Column(JSON, nullable=False)
    missing_concepts = Column(JSON, nullable=False)
    strengths = Column(JSON, nullable=False)
    weak_areas = Column(JSON, nullable=False)
    interviewer_notes = Column(JSON, nullable=False)
    
    completeness = Column(String, default="complete") # complete, ended_early_time_budget, ended_early_technical
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)
