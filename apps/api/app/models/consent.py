from sqlalchemy import Column, String, ForeignKey, DateTime
import datetime
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Consent(Base):
    __tablename__ = "consents"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    consent_version = Column(String, nullable=False)
    consent_text_hash = Column(String, nullable=False)
    granted_at = Column(DateTime, default=datetime.datetime.utcnow)
    ip_address = Column(String, nullable=True)
    purpose = Column(String, nullable=False) # e.g. "resume_processing", "voice_recording", "analytics"
