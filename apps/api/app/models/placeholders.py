from sqlalchemy import Column, String, DateTime
import datetime
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())



class InterviewSession(Base):
    __tablename__ = "interview_sessions"
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, nullable=False)
    company_id = Column(String, nullable=False)
    role = Column(String, nullable=False)
    status = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
