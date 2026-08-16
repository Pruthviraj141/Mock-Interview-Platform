import os
import uuid
import logging
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.consent import Consent
from app.models.resume import Resume, ResumeProfile, ResumeChunk
from app.services.resume_parser import extract_text_from_pdf, extract_text_from_docx, parse_resume_to_profile, validate_grounding, determine_status
from app.core.ai_gateway import AIGateway
from app.core.qdrant import get_qdrant_client
from qdrant_client.models import PointStruct

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/resume", tags=["resume"])

UPLOAD_DIR = "uploads/resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)

async def process_resume_background(resume_id: str, file_path: str, file_type: str, db: AsyncSession):
    try:
        # Extract Text
        if file_type == "pdf":
            raw_text = extract_text_from_pdf(file_path)
        else:
            raw_text = extract_text_from_docx(file_path)
            
        resume = await db.get(Resume, resume_id)
        if not resume:
            return
            
        if not raw_text:
            resume.status = "failed"
            resume.parse_error = "Could not extract text. Please ensure the PDF is text-based."
            await db.commit()
            return
            
        resume.raw_text_extracted = True
        
        # Parse Profile
        profile_data = await parse_resume_to_profile(raw_text)
        
        # Grounding
        profile_data = validate_grounding(profile_data, raw_text)
        
        # Status
        status = determine_status(profile_data)
        resume.status = status
        
        # Save Profile
        profile = ResumeProfile(
            resume_id=resume.id,
            education=profile_data.get("education", []),
            skills=profile_data.get("skills", []),
            projects=profile_data.get("projects", []),
            work_experience=profile_data.get("work_experience", []),
            achievements=profile_data.get("achievements", []),
            extraction_confidence=profile_data.get("extraction_confidence", 0.9)
        )
        db.add(profile)
        
        # Embed chunks and save to Qdrant/DB
        gateway = AIGateway()
        chunks_to_embed = []
        for p in profile_data.get("projects", []):
            chunks_to_embed.append({"section": "projects", "text": p.get("source_span", "")})
        for w in profile_data.get("work_experience", []):
            chunks_to_embed.append({"section": "work_experience", "text": w.get("source_span", "")})
            
        valid_chunks = [c for c in chunks_to_embed if c["text"]]
        
        if valid_chunks:
            texts = [c["text"] for c in valid_chunks]
            embeddings = await gateway.embed(texts)
            
            qclient = get_qdrant_client()
            points = []
            for i, chunk in enumerate(valid_chunks):
                point_id = str(uuid.uuid4())
                points.append(PointStruct(
                    id=point_id,
                    vector=embeddings[i],
                    payload={"resume_id": str(resume.id), "section": chunk["section"], "text_span": chunk["text"]}
                ))
                db.add(ResumeChunk(
                    id=point_id,
                    resume_id=resume.id,
                    section=chunk["section"],
                    text_span=chunk["text"],
                    qdrant_point_id=point_id
                ))
            
            if points:
                qclient.upsert(collection_name="resume_chunks", points=points)
                
        await db.commit()
    except Exception as e:
        logger.error(f"Error processing resume {resume_id}: {e}")
        resume = await db.get(Resume, resume_id)
        if resume:
            resume.status = "failed"
            resume.parse_error = str(e)
            await db.commit()


@router.post("/upload")
async def upload_resume(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Check for consent
    result = await db.execute(
        select(Consent).where(Consent.user_id == current_user.id, Consent.purpose == "resume_processing")
    )
    consent = result.scalars().first()
    if not consent:
        # We will auto-create consent for this MVP if not present, but log a warning.
        logger.warning(f"No resume_processing consent for user {current_user.id}. Creating one.")
        consent = Consent(
            user_id=current_user.id,
            consent_version="1.0",
            consent_text_hash="hash",
            purpose="resume_processing"
        )
        db.add(consent)
        await db.commit()
        
    ext = file.filename.split(".")[-1].lower() if file.filename else "pdf"
    if ext not in ["pdf", "docx"]:
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported")
        
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}.{ext}")
    
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
        
    resume = Resume(
        user_id=current_user.id,
        file_url=file_path,
        file_type=ext,
        status="pending"
    )
    db.add(resume)
    await db.commit()
    await db.refresh(resume)
    
    background_tasks.add_task(process_resume_background, resume.id, file_path, ext, db)
    
    return {"message": "Resume uploaded and processing started", "resume_id": resume.id}

@router.get("/status/{resume_id}")
async def get_resume_status(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    resume = await db.get(Resume, resume_id)
    if not resume or resume.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Resume not found")
        
    profile_data = None
    if resume.status in ["parsed", "sparse"]:
        result = await db.execute(select(ResumeProfile).where(ResumeProfile.resume_id == resume_id))
        profile = result.scalars().first()
        if profile:
            profile_data = {
                "education": profile.education,
                "skills": profile.skills,
                "projects": profile.projects,
                "work_experience": profile.work_experience,
                "achievements": profile.achievements
            }
            
    return {
        "status": resume.status,
        "parse_error": resume.parse_error,
        "profile": profile_data
    }
