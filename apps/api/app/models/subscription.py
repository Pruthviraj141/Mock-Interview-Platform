from sqlalchemy import Column, String, DateTime
import datetime
import uuid
from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, nullable=True) # Either user_id or org_id
    org_id = Column(String, nullable=True)
    plan = Column(String, nullable=False) # free, pro, campus
    status = Column(String, nullable=False) # active, past_due, cancelled
    billing_provider = Column(String, nullable=False) # razorpay, stripe
    provider_subscription_id = Column(String, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
