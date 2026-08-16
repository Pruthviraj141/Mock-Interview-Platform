import logging
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.resume import ResumeProfile, ResumeChunk
from app.core.ai_gateway import AIGateway
from app.core.qdrant import get_qdrant_client
from qdrant_client.models import Filter, FieldCondition, MatchValue

logger = logging.getLogger(__name__)

class ResumeAgent:
    def __init__(self, db_session: AsyncSession, resume_id: str):
        self.db = db_session
        self.resume_id = resume_id
        self.gateway = AIGateway()
        self.qdrant = get_qdrant_client()
        
    async def get_profile(self) -> dict:
        result = await self.db.execute(
            select(ResumeProfile).where(ResumeProfile.resume_id == self.resume_id)
        )
        profile = result.scalars().first()
        if not profile:
            return {}
            
        return {
            "education": profile.education,
            "skills": profile.skills,
            "projects": profile.projects,
            "work_experience": profile.work_experience,
            "achievements": profile.achievements
        }
        
    async def get_relevant_chunk(self, topic: str, k: int = 1) -> str:
        """Retrieves the most relevant chunk from Qdrant based on a topic."""
        try:
            # Generate embedding for the topic query
            query_embedding = (await self.gateway.embed([topic]))[0]
            
            # Search Qdrant
            hits = self.qdrant.search(
                collection_name="resume_chunks",
                query_vector=query_embedding,
                query_filter=Filter(
                    must=[
                        FieldCondition(
                            key="resume_id",
                            match=MatchValue(value=str(self.resume_id))
                        )
                    ]
                ),
                limit=k
            )
            
            if hits:
                return hits[0].payload.get("text_span", "")
            return ""
        except Exception as e:
            logger.error(f"Failed to query Qdrant for resume_id {self.resume_id}: {e}")
            return ""

    async def generate_verification_question(self) -> str:
        """Generates a verification question based on the resume profile for the resume_check phase."""
        profile = await self.get_profile()
        if not profile:
            return "Could you tell me a little bit about your background?"
            
        projects = profile.get("projects", [])
        work_experience = profile.get("work_experience", [])
        
        prompt = f"""
        You are an interviewer doing a 'resume check'. You want to verify a specific claim on the candidate's resume.
        Pick one project or work experience item and formulate ONE specific, grounded question about it.
        Reference the actual source text so the candidate knows you read their resume.
        
        Projects: {projects}
        Work Experience: {work_experience}
        
        If both are empty, ask a general question about their education or skills.
        Return ONLY the question string, nothing else.
        """
        
        response = await self.gateway.generate(prompt, temperature=0.7, task_type="realtime_reasoning")
        return response.strip()

    async def generate_project_question(self, topic: str = "") -> str:
        """Generates a project question, using Qdrant retrieval if a specific topic is requested."""
        profile = await self.get_profile()
        if not profile or not profile.get("projects"):
            # Fallback for sparse resumes
            return "I see your resume doesn't list many projects. Could you describe a time you had to learn a new technical concept on your own?"
            
        chunk_context = ""
        if topic:
            chunk_context = await self.get_relevant_chunk(topic)
            
        prompt = f"""
        You are a technical interviewer asking a deep question about a candidate's project.
        
        Context from their resume:
        {chunk_context if chunk_context else profile.get('projects')}
        
        Topic of interest (if any): {topic}
        
        Formulate a specific question diving into the architecture, challenges, or decisions made in one of these projects.
        Return ONLY the question string, nothing else.
        """
        
        response = await self.gateway.generate(prompt, temperature=0.7, task_type="realtime_reasoning")
        return response.strip()
