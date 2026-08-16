import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Boolean, Float, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class Resume(Base):
    __tablename__ = "resumes"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    file_url = Column(String, nullable=False)
    file_type = Column(String, nullable=False)  # pdf or docx
    uploaded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    status = Column(String, nullable=False, default="pending")  # pending, parsed, failed, sparse
    raw_text_extracted = Column(Boolean, default=False)
    parse_error = Column(Text, nullable=True)

    profile = relationship("ResumeProfile", back_populates="resume", uselist=False, cascade="all, delete-orphan")
    chunks = relationship("ResumeChunk", back_populates="resume", cascade="all, delete-orphan")


class ResumeProfile(Base):
    __tablename__ = "resume_profiles"

    id = Column(String, primary_key=True, default=generate_uuid)
    resume_id = Column(String, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, unique=True)
    education = Column(JSON, nullable=False, default=list)
    skills = Column(JSON, nullable=False, default=list)
    projects = Column(JSON, nullable=False, default=list)
    work_experience = Column(JSON, nullable=False, default=list)
    achievements = Column(JSON, nullable=False, default=list)
    extracted_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    extraction_confidence = Column(Float, nullable=True)

    resume = relationship("Resume", back_populates="profile")


class ResumeChunk(Base):
    __tablename__ = "resume_chunks"

    id = Column(String, primary_key=True, default=generate_uuid)
    resume_id = Column(String, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False)
    section = Column(String, nullable=False)
    text_span = Column(Text, nullable=False)
    qdrant_point_id = Column(String, nullable=False)

    resume = relationship("Resume", back_populates="chunks")
