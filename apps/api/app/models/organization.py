from sqlalchemy import Column, String, Integer, DateTime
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
