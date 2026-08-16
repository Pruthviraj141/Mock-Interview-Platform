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

class ProviderSettingsUpdate(BaseModel):
    provider_preference: Optional[str] = None
    provider_model_preference: Optional[str] = None
    api_key: Optional[str] = None

class ProviderSettingsResponse(BaseModel):
    provider_preference: Optional[str]
    provider_model_preference: Optional[str]
    has_api_key: bool
    usage_allowance: int
    usage_consumed: int
