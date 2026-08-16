import datetime
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.organization import CohortAnalyticsCache
from app.models.analytics import StudentReadinessCache
from app.models.user import Membership

logger = logging.getLogger(__name__)

async def recompute_cohort_analytics(db: AsyncSession, org_id: str):
    logger.info(f"Recomputing cohort analytics for org {org_id}")
    
    # 1. Fetch all student readiness caches for this org
    # We join Membership and StudentReadinessCache
    res = await db.execute(
        select(StudentReadinessCache)
        .join(Membership, Membership.user_id == StudentReadinessCache.user_id)
        .filter(Membership.org_id == org_id)
    )
    student_caches = res.scalars().all()
    
    # 2. Total roster size
    roster_res = await db.execute(
        select(Membership).filter(Membership.org_id == org_id)
    )
    total_roster_size = len(roster_res.scalars().all())
    
    # 3. Aggregate
    valid_readiness = [c.overall_readiness for c in student_caches if c.overall_readiness is not None]
    
    average_readiness = None
    if valid_readiness:
        average_readiness = round(sum(valid_readiness) / len(valid_readiness), 1)
        
    readiness_distribution = {"<40%": 0, "40-70%": 0, "70%+": 0}
    for r in valid_readiness:
        if r < 40:
            readiness_distribution["<40%"] += 1
        elif r < 70:
            readiness_distribution["40-70%"] += 1
        else:
            readiness_distribution["70%+"] += 1
            
    # Per company averages
    company_scores = {}
    weak_areas_counts = {}
    active_students = 0
    
    now = datetime.datetime.utcnow()
    
    for c in student_caches:
        # Check active (practiced in last 30 days)
        if c.last_computed_at and (now - c.last_computed_at).days <= 30:
            active_students += 1
            
        for comp_data in c.per_company:
            comp_id = comp_data.get("company_id")
            readiness = comp_data.get("readiness")
            if comp_id and readiness is not None:
                if comp_id not in company_scores:
                    company_scores[comp_id] = []
                company_scores[comp_id].append(readiness)
                
        # Weak area frequencies (only count if they have a weak area with actual trend data or lowest score)
        for wa in c.weak_areas:
            topic = wa.get("topic")
            if topic:
                weak_areas_counts[topic] = weak_areas_counts.get(topic, 0) + 1
                
    per_company_averages = {}
    for comp, scores in company_scores.items():
        if scores:
            per_company_averages[comp] = round(sum(scores) / len(scores), 1)
            
    # 4. Save to DB
    cache_res = await db.execute(select(CohortAnalyticsCache).filter(CohortAnalyticsCache.org_id == org_id))
    cache = cache_res.scalars().first()
    
    if not cache:
        cache = CohortAnalyticsCache(org_id=org_id)
        db.add(cache)
        
    cache.average_readiness = average_readiness
    cache.readiness_distribution = readiness_distribution
    cache.per_company_averages = per_company_averages
    cache.weak_area_frequencies = weak_areas_counts
    cache.active_student_count = active_students
    cache.total_roster_size = total_roster_size
    cache.computed_at = datetime.datetime.utcnow()
    
    await db.commit()
    logger.info(f"Cohort analytics updated for org {org_id}")

async def get_or_recompute_cohort_analytics(db: AsyncSession, org_id: str, debounce_hours: int = 1) -> CohortAnalyticsCache:
    res = await db.execute(select(CohortAnalyticsCache).filter(CohortAnalyticsCache.org_id == org_id))
    cache = res.scalars().first()
    
    now = datetime.datetime.utcnow()
    
    if not cache or not cache.computed_at or (now - cache.computed_at).total_seconds() > (debounce_hours * 3600):
        # Fire and forget recompute (for now we await it since we don't have a background queue runner here easily, 
        # but in production this would be a background task). For this MVP, we compute synchronously if stale.
        await recompute_cohort_analytics(db, org_id)
        res = await db.execute(select(CohortAnalyticsCache).filter(CohortAnalyticsCache.org_id == org_id))
        cache = res.scalars().first()
        
    return cache
