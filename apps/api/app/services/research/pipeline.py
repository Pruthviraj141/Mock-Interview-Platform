import json
import logging
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session
from app.models.company import Company, CompanyResearchJob, EvidenceSource, EvidenceClaim, CompanyProfile
from app.services.research.search_provider import DuckDuckGoSearchProvider, fetch_and_clean_page
from app.services.research.scoring import determine_source_type, compute_reliability_score, determine_provenance_tag
from app.core.ai_gateway import AIGateway
from app.core.qdrant import QdrantManager, get_qdrant_client

logger = logging.getLogger(__name__)

async def extract_claims_from_text(gateway: AIGateway, company_name: str, role: str, text: str) -> list:
    """Extract structured claims from raw web text using AIGateway."""
    if not text.strip():
        return []
        
    prompt = f"""
    You are an AI research assistant. Extract interview process claims for the role of '{role}' at the company '{company_name}'.
    
    Extract concrete claims about:
    1. Interview stages (e.g., "OA", "Technical Round 1", "HR Round")
    2. Common technical topics/questions (e.g., "Dynamic Programming", "System Design", "DBMS")
    3. Process details (e.g., "Code on whiteboard", "Takes 3 weeks")
    
    If no relevant information is found, return an empty array.
    Return ONLY a JSON array of objects with keys: "claim_text" (the specific fact), "topic" (a short category string like "interview_stage", "technical_topic", "process_detail").
    
    Source text:
    ---
    {text[:8000]}
    ---
    """
    
    try:
        response = await gateway.generate(prompt, temperature=0.1, task_type="structured_extraction")
        
        # Parse JSON
        start_idx = response.find('[')
        end_idx = response.rfind(']') + 1
        if start_idx != -1 and end_idx != -1:
            return json.loads(response[start_idx:end_idx])
        return []
    except Exception as e:
        logger.error(f"Error extracting claims: {e}")
        return []

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

async def execute_research_job(db: AsyncSession, job_id: str):
    """Background task to execute a company research job."""
    result = await db.execute(select(CompanyResearchJob).filter(CompanyResearchJob.id == job_id))
    job = result.scalars().first()
    if not job:
        return
        
    job.status = "running"
    job.started_at = datetime.now(timezone.utc)
    await db.commit()
    
    try:
        result = await db.execute(select(Company).filter(Company.id == job.company_id))
        company = result.scalars().first()
        if not company:
            raise ValueError("Company not found")
            
        provider = DuckDuckGoSearchProvider()
        gateway = AIGateway()
        qdrant = QdrantManager()
        
        # 1. Search
        topic_seeds = ["interview process", "interview questions", "glassdoor", "leetcode"]
        search_results = await provider.query(company.name, job.role, topic_seeds)
        
        # Limit to top 10 results to save time/cost
        search_results = search_results[:10]
        
        all_claims = []
        source_count = 0
        
        # 2. Fetch & Extract
        for res in search_results:
            url = res["url"]
            text = await fetch_and_clean_page(url)
            if not text:
                continue
                
            source_type = determine_source_type(url, company.name)
            reliability_score = compute_reliability_score(source_type, 1)
            
            source_record = EvidenceSource(
                company_id=company.id,
                role=job.role,
                url=url,
                source_type=source_type,
                reliability_score=reliability_score,
                raw_extract_hash=str(hash(text))
            )
            db.add(source_record)
            await db.commit()
            
            claims = await extract_claims_from_text(gateway, company.name, job.role, text)
            if claims:
                source_count += 1
                for c in claims:
                    # Basic Semantic Clustering (simulated for now, real embedding in Qdrant)
                    # We will embed and store in Qdrant
                    claim_text = c.get("claim_text")
                    topic = c.get("topic")
                    if not claim_text or not topic:
                        continue
                        
                    # Vector embedding
                    vector = await gateway.embed([claim_text])
                    if vector and len(vector) > 0:
                        import uuid
                        point_id = str(uuid.uuid4())
                        # In real scenario, we check qdrant for similarity to cluster. 
                        # For now, we will do an exact match check on similar texts or just rely on Qdrant later.
                        # We'll just do a naive corroboration here, and store in Qdrant.
                        
                        # Store in Qdrant
                        from qdrant_client.models import PointStruct
                        client = get_qdrant_client()
                        client.upsert(
                            collection_name="company_evidence",
                            points=[
                                PointStruct(
                                    id=point_id,
                                    vector=vector[0],
                                    payload={
                                        "company_id": str(company.id),
                                        "role": job.role,
                                        "claim": claim_text,
                                        "topic": topic
                                    }
                                )
                            ]
                        )
                        
                        claim_record = EvidenceClaim(
                            evidence_source_id=source_record.id,
                            claim_text=claim_text,
                            topic=topic,
                            corroboration_count=1, # Default
                            qdrant_point_id=point_id
                        )
                        db.add(claim_record)
                        all_claims.append(claim_record)
                        
        await db.commit()
        
        # 3. Deduplication and Corroboration pass (Simple Naive Clustering)
        # Group by topic, then naive string similarity or rely on Qdrant search.
        # Since we just inserted them, let's just group by topic and boost corroboration_count
        topic_weights = {}
        for claim in all_claims:
            t = claim.topic.lower()
            if t not in topic_weights:
                topic_weights[t] = {"count": 0, "max_reliability": 0.0, "sources": set()}
                
            topic_weights[t]["count"] += 1
            topic_weights[t]["sources"].add(claim.evidence_source_id)
            res = await db.execute(select(EvidenceSource).filter(EvidenceSource.id == claim.evidence_source_id))
            source = res.scalars().first()
            if source and source.reliability_score > topic_weights[t]["max_reliability"]:
                topic_weights[t]["max_reliability"] = source.reliability_score
                
        # Upgrade claims based on clustering
        for claim in all_claims:
            t = claim.topic.lower()
            sources_count = len(topic_weights[t]["sources"])
            claim.corroboration_count = sources_count
            
            # If forum and corroborated, we upgrade the source score
            res = await db.execute(select(EvidenceSource).filter(EvidenceSource.id == claim.evidence_source_id))
            source = res.scalars().first()
            if source:
                new_score = compute_reliability_score(source.source_type, sources_count)
                if new_score != source.reliability_score:
                    source.reliability_score = new_score
                    
        await db.commit()
        
        # 4. Generate Profile
        common_topics = []
        for t, data in topic_weights.items():
            provenance = determine_provenance_tag(data["max_reliability"], len(data["sources"]))
            common_topics.append({
                "topic": t,
                "weight": data["count"],
                "provenance": provenance,
                "confidence": data["max_reliability"]
            })
            
        # Sort by weight descending
        common_topics.sort(key=lambda x: x["weight"], reverse=True)
        
        overall_confidence = sum([c["confidence"] for c in common_topics]) / len(common_topics) if common_topics else 0.0
        
        profile = CompanyProfile(
            company_id=company.id,
            role=job.role,
            generated_at=datetime.now(timezone.utc),
            expires_at=datetime.now(timezone.utc) + timedelta(days=14),
            common_topics=common_topics,
            interview_stages=[],
            evidence_count=len(all_claims),
            source_count=source_count,
            confidence_overall=overall_confidence
        )
        db.add(profile)
        
        job.status = "complete"
        job.completed_at = datetime.now(timezone.utc)
        await db.commit()
        
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        job.status = "failed"
        job.error = str(e)
        job.completed_at = datetime.now(timezone.utc)
        await db.commit()
