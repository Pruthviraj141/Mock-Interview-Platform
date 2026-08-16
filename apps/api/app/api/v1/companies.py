import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy.future import select
from typing import List, Optional
from datetime import datetime, timezone
import json

from app.database import get_db
from app.api.deps import get_current_user
from app.models.company import Company, CompanyProfile, CompanyResearchJob
from app.services.research.pipeline import execute_research_job

logger = logging.getLogger(__name__)
router = APIRouter()

def serialize_profile(profile: CompanyProfile):
    return {
        "id": profile.id,
        "company_id": profile.company_id,
        "role": profile.role,
        "generated_at": profile.generated_at.isoformat() if profile.generated_at else None,
        "expires_at": profile.expires_at.isoformat() if profile.expires_at else None,
        "common_topics": profile.common_topics,
        "evidence_count": profile.evidence_count,
        "source_count": profile.source_count,
        "confidence_overall": profile.confidence_overall
    }

@router.get("/")
def list_companies(db: Session = Depends(get_db)):
    """List all cached company profiles."""
    companies = db.query(Company).all()
    results = []
    for c in companies:
        profile = db.query(CompanyProfile).filter(CompanyProfile.company_id == c.id).first()
        results.append({
            "id": c.id,
            "name": c.name,
            "slug": c.slug,
            "industry": c.industry,
            "logo_url": c.logo_url,
            "has_profile": profile is not None,
            "confidence_overall": profile.confidence_overall if profile else None,
            "evidence_count": profile.evidence_count if profile else 0,
        })
    return results

@router.get("/{slug}")
def get_company_profile(slug: str, role: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user = Depends(get_current_user)):
    """Get a company profile, triggering research if none exists or it's stale."""
    company = db.query(Company).filter(Company.slug == slug).first()
    if not company:
        # Auto-create company stub if not exists
        company = Company(name=slug.replace("-", " ").title(), slug=slug)
        db.add(company)
        db.commit()
        db.refresh(company)

    profile = db.query(CompanyProfile).filter(CompanyProfile.company_id == company.id, CompanyProfile.role == role).first()
    
    needs_research = False
    if not profile:
        needs_research = True
    elif profile.expires_at < datetime.now(timezone.utc):
        needs_research = True

    if needs_research:
        # Check if job already running
        existing_job = db.query(CompanyResearchJob).filter(
            CompanyResearchJob.company_id == company.id,
            CompanyResearchJob.role == role,
            CompanyResearchJob.status.in_(["queued", "running"])
        ).first()
        
        if not existing_job:
            job = CompanyResearchJob(
                company_id=company.id,
                role=role,
                triggered_by_user_id=current_user.id
            )
            db.add(job)
            db.commit()
            db.refresh(job)
            
            # Enqueue background task
            background_tasks.add_task(execute_research_job, db, job.id)
            
        if not profile:
            # Send back the job status since we don't have a profile yet
            return {
                "status": "researching",
                "company": {"id": company.id, "name": company.name, "slug": company.slug},
                "job_id": existing_job.id if existing_job else job.id
            }
            
    # Return profile (can be stale if needs_research was true, serving from cache per spec)
    return {
        "status": "ready",
        "company": {"id": company.id, "name": company.name, "slug": company.slug},
        "profile": serialize_profile(profile)
    }
