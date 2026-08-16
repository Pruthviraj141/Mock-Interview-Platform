from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class ConsentCreate(BaseModel):
    purpose: str
    consent_version: str
    consent_text_hash: str

class SubscriptionResponse(BaseModel):
    id: str
    plan: str
    status: str
    current_period_end: Optional[datetime]

    class Config:
        from_attributes = True

class OrganizationCreate(BaseModel):
    name: str
    plan: str = "free"

class AdminCreate(BaseModel):
    email: str
    name: str
    password: str
