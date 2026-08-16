import os
import json
import logging
import pdfplumber
import docx
from app.core.ai_gateway import AIGateway
import re

logger = logging.getLogger(__name__)

def extract_text_from_pdf(file_path: str) -> str:
    text = ""
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        logger.error(f"Failed to extract text from PDF: {e}")
    return text.strip()

def extract_text_from_docx(file_path: str) -> str:
    text = ""
    try:
        doc = docx.Document(file_path)
        for para in doc.paragraphs:
            text += para.text + "\n"
    except Exception as e:
        logger.error(f"Failed to extract text from DOCX: {e}")
    return text.strip()

async def parse_resume_to_profile(raw_text: str) -> dict:
    prompt = f"""
    You are an expert technical recruiter parsing an Indian engineering student's resume.
    Extract the following profile data strictly from the text provided.
    
    IMPORTANT RULES:
    1. NEVER invent, infer, or hallucinate skills, projects, or experience that are not literally mentioned.
    2. The `source_span` field MUST be an EXACT SUBSTRING of the raw text provided. If you cannot find an exact substring, do not extract it.
    3. Handle sparse resumes gracefully. If there are no projects or no work experience, return an empty array []. Do NOT pad with fake content.
    4. Handle dense comma-separated skills lines accurately (e.g. "Python, Java, C++").
    
    Output exactly the following JSON structure:
    {{
      "education": [
        {{"institution": "str", "degree": "str", "branch": "str | null", "cgpa_or_percentage": "str | null", "graduation_year": "str | null"}}
      ],
      "skills": [
        {{"name": "str", "category": "language | framework | tool | concept", "source_span": "exact substring from raw text"}}
      ],
      "projects": [
        {{"title": "str", "description": "str", "technologies": ["str"], "source_span": "exact substring from raw text"}}
      ],
      "work_experience": [
        {{"role": "str", "organization": "str", "duration": "str | null", "responsibilities": ["str"], "source_span": "exact substring from raw text"}}
      ],
      "achievements": ["str"],
      "extraction_confidence": 0.95
    }}

    Raw Resume Text:
    {raw_text}
    """
    
    response_schema = {
        "type": "object",
        "properties": {
            "education": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "institution": {"type": "string"},
                        "degree": {"type": "string"},
                        "branch": {"type": ["string", "null"]},
                        "cgpa_or_percentage": {"type": ["string", "null"]},
                        "graduation_year": {"type": ["string", "null"]}
                    },
                    "required": ["institution", "degree"]
                }
            },
            "skills": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "category": {"type": "string"},
                        "source_span": {"type": "string"}
                    },
                    "required": ["name", "category", "source_span"]
                }
            },
            "projects": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "technologies": {"type": "array", "items": {"type": "string"}},
                        "source_span": {"type": "string"}
                    },
                    "required": ["title", "description", "technologies", "source_span"]
                }
            },
            "work_experience": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "role": {"type": "string"},
                        "organization": {"type": "string"},
                        "duration": {"type": ["string", "null"]},
                        "responsibilities": {"type": "array", "items": {"type": "string"}},
                        "source_span": {"type": "string"}
                    },
                    "required": ["role", "organization", "responsibilities", "source_span"]
                }
            },
            "achievements": {"type": "array", "items": {"type": "string"}},
            "extraction_confidence": {"type": "number"}
        },
        "required": ["education", "skills", "projects", "work_experience", "achievements", "extraction_confidence"]
    }
    
    gateway = AIGateway()
    response_text = await gateway.generate(
        prompt, 
        temperature=0.1, 
        max_tokens=2048, 
        task_type="structured_extraction",
        response_schema=response_schema
    )
    
    try:
        clean_text = response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:-3].strip()
        elif clean_text.startswith("```"):
            clean_text = clean_text[3:-3].strip()
            
        profile = json.loads(clean_text)
        return profile
    except Exception as e:
        logger.error(f"Failed to parse AIGateway resume extraction: {e}")
        return {
            "education": [],
            "skills": [],
            "projects": [],
            "work_experience": [],
            "achievements": [],
            "extraction_confidence": 0.0
        }

def normalize_text(text: str) -> str:
    # Normalize whitespaces for substring comparison
    return re.sub(r'\s+', ' ', text).strip().lower()

def validate_grounding(profile: dict, raw_text: str) -> dict:
    normalized_raw = normalize_text(raw_text)
    
    def is_grounded(span: str) -> bool:
        if not span:
            return False
        return normalize_text(span) in normalized_raw
        
    # Filter skills
    valid_skills = [s for s in profile.get("skills", []) if is_grounded(s.get("source_span", ""))]
    
    # Filter projects
    valid_projects = [p for p in profile.get("projects", []) if is_grounded(p.get("source_span", ""))]
    
    # Filter work experience
    valid_work = [w for w in profile.get("work_experience", []) if is_grounded(w.get("source_span", ""))]
    
    profile["skills"] = valid_skills
    profile["projects"] = valid_projects
    profile["work_experience"] = valid_work
    
    return profile

def determine_status(profile: dict) -> str:
    # A resume is considered sparse if it has no meaningful content
    # in projects, work experience, and very few skills.
    projects_count = len(profile.get("projects", []))
    work_count = len(profile.get("work_experience", []))
    skills_count = len(profile.get("skills", []))
    
    if projects_count == 0 and work_count == 0 and skills_count < 3:
        return "sparse"
        
    return "parsed"
