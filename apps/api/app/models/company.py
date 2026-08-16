import uuid
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, JSON, Integer
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Company(Base):
    __tablename__ = "companies"

    id = Column(String, primary_key=True, default=generate_uuid)
    name = Column(String, nullable=False, unique=True)
    slug = Column(String, nullable=False, unique=True, index=True)
    industry = Column(String, nullable=True)
    logo_url = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    research_jobs = relationship("CompanyResearchJob", back_populates="company", cascade="all, delete-orphan")
    profiles = relationship("CompanyProfile", back_populates="company", cascade="all, delete-orphan")


class CompanyResearchJob(Base):
    __tablename__ = "company_research_jobs"

    id = Column(String, primary_key=True, default=generate_uuid)
    company_id = Column(String, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)
    status = Column(String, nullable=False, default="queued") # queued | running | complete | failed
    triggered_by_user_id = Column(String, ForeignKey("users.id"), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error = Column(String, nullable=True)

    company = relationship("Company", back_populates="research_jobs")


class EvidenceSource(Base):
    __tablename__ = "evidence_sources"

    id = Column(String, primary_key=True, default=generate_uuid)
    company_id = Column(String, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)
    url = Column(String, nullable=False)
    source_type = Column(String, nullable=False) # official_site|official_jd|placement_cell|candidate_report|community_report|forum|blog
    reliability_score = Column(Float, nullable=False)
    fetched_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    raw_extract_hash = Column(String, nullable=True)

    claims = relationship("EvidenceClaim", back_populates="source", cascade="all, delete-orphan")


class EvidenceClaim(Base):
    __tablename__ = "evidence_claims"

    id = Column(String, primary_key=True, default=generate_uuid)
    evidence_source_id = Column(String, ForeignKey("evidence_sources.id", ondelete="CASCADE"), nullable=False)
    claim_text = Column(String, nullable=False)
    topic = Column(String, nullable=False)
    corroboration_count = Column(Integer, default=1)
    qdrant_point_id = Column(String, nullable=True)

    source = relationship("EvidenceSource", back_populates="claims")


class CompanyProfile(Base):
    __tablename__ = "company_profiles"

    id = Column(String, primary_key=True, default=generate_uuid)
    company_id = Column(String, ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)
    generated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    expires_at = Column(DateTime(timezone=True), nullable=False)
    common_topics = Column(JSON, default=list) # [{topic, weight, provenance, confidence}]
    interview_stages = Column(JSON, default=list)
    evidence_count = Column(Integer, default=0)
    source_count = Column(Integer, default=0)
    confidence_overall = Column(Float, default=0.0)

    company = relationship("Company", back_populates="profiles")
