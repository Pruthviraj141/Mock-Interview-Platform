from sqlalchemy import Column, String, DateTime
import datetime
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class PlatformConfig(Base):
    __tablename__ = "platform_configs"
    id = Column(String, primary_key=True, default=generate_uuid)
    key = Column(String, unique=True, index=True, nullable=False)
    value = Column(String, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
