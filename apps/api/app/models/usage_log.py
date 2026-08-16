import uuid
import datetime
from sqlalchemy import Column, String, ForeignKey, DateTime, Integer, Float
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class UsageLog(Base):
    __tablename__ = "usage_logs"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    provider = Column(String, nullable=False)
    model = Column(String, nullable=False)
    task_type = Column(String, nullable=False)
    estimated_tokens = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
