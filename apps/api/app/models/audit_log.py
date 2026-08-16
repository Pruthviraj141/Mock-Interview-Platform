from sqlalchemy import Column, String, DateTime
import datetime
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(String, primary_key=True, default=generate_uuid)
    actor_user_id = Column(String, nullable=False)
    action = Column(String, nullable=False)
    target_type = Column(String, nullable=False)
    target_id = Column(String, nullable=False)
    metadata_json = Column(String, nullable=True) # Storing json as string for sqlite compatibility
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
