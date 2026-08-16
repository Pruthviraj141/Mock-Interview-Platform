from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey
import datetime
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class InterviewTurn(Base):
    __tablename__ = "interview_turns"
    id = Column(String, primary_key=True, default=generate_uuid)
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False)
    speaker = Column(String, nullable=False) # 'student' or 'ai'
    text = Column(String, nullable=False)
    started_at = Column(DateTime, nullable=False, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    ended_at = Column(DateTime, nullable=True)
    was_interrupted = Column(Boolean, default=False)
