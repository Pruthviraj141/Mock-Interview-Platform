import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import AsyncSessionLocal
from app.models.user import User
from app.models.placeholders import InterviewSession
from app.models.evaluation import InterviewEvaluation
from app.services.evaluation.analytics import recompute_student_readiness, _get_or_create_cache
import datetime

async def run_test():
    async with AsyncSessionLocal() as db:
        # Create a test user
        user = User(email="test_analytics@example.com", name="Test Analytics")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        
        now = datetime.datetime.utcnow()
        
        # Test 1: Empty state
        await recompute_student_readiness(db, user.id)
        cache = await _get_or_create_cache(db, user.id)
        print("Empty State:", cache.overall_readiness, cache.overall_confidence)
        
        # Test 2: 1 Session (Low Confidence)
        sess1 = InterviewSession(user_id=user.id, company_id="TCS", role="SWE", status="completed", created_at=now - datetime.timedelta(days=30))
        db.add(sess1)
        await db.commit()
        await db.refresh(sess1)
        
        eval1 = InterviewEvaluation(
            session_id=sess1.id,
            overall_score=60,
            dimensions={"System Design": {"score": 60, "rationale": "ok"}},
            missing_concepts=[], strengths=[], weak_areas=[], interviewer_notes=[],
            completeness="complete",
            generated_at=now - datetime.timedelta(days=30)
        )
        db.add(eval1)
        await db.commit()
        
        await recompute_student_readiness(db, user.id)
        cache = await _get_or_create_cache(db, user.id)
        print("1 Session:", cache.overall_readiness, cache.overall_confidence) # Should be 60, low
        
        # Test 3: Old strong session vs New weak session (Recency Weighting)
        sess2 = InterviewSession(user_id=user.id, company_id="TCS", role="SWE", status="completed", created_at=now - datetime.timedelta(days=2))
        db.add(sess2)
        await db.commit()
        await db.refresh(sess2)
        
        eval2 = InterviewEvaluation(
            session_id=sess2.id,
            overall_score=90,
            dimensions={"System Design": {"score": 90, "rationale": "good"}},
            missing_concepts=[], strengths=[], weak_areas=[], interviewer_notes=[],
            completeness="complete",
            generated_at=now - datetime.timedelta(days=2)
        )
        db.add(eval2)
        await db.commit()
        
        await recompute_student_readiness(db, user.id)
        cache = await _get_or_create_cache(db, user.id)
        print("2 Sessions (Old 60 vs New 90):", cache.overall_readiness, cache.overall_confidence)
        # Weight for 30 days ago = 0.5 ^ (30/21) = ~0.37
        # Weight for 2 days ago = 0.5 ^ (2/21) = ~0.93
        # Expected: (60 * 0.37 + 90 * 0.93) / (1.3) = ~81
        
        # Test 4: Weak Area Trends (improving)
        sess3 = InterviewSession(user_id=user.id, company_id="Google", role="SWE", status="completed", created_at=now)
        db.add(sess3)
        await db.commit()
        await db.refresh(sess3)
        
        eval3 = InterviewEvaluation(
            session_id=sess3.id,
            overall_score=95,
            dimensions={"System Design": {"score": 95, "rationale": "great"}},
            missing_concepts=[], strengths=[], weak_areas=[], interviewer_notes=[],
            completeness="complete",
            generated_at=now
        )
        db.add(eval3)
        await db.commit()
        
        await recompute_student_readiness(db, user.id)
        cache = await _get_or_create_cache(db, user.id)
        print("3 Sessions (Trend test):", [w["trend"] for w in cache.weak_areas]) # Should be "improving"
        print("Recommended Today:", cache.recommended_today)
        
        # Cleanup
        await db.delete(user) # Should cascade delete cache and target companies and sessions
        await db.commit()
        
        print("Done testing.")

if __name__ == "__main__":
    asyncio.run(run_test())
