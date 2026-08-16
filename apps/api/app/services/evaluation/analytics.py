import datetime
import math
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.analytics import StudentReadinessCache, UserTargetCompany
from app.models.evaluation import InterviewEvaluation
from app.models.placeholders import InterviewSession

logger = logging.getLogger(__name__)

# Constants for confidence bands
CONFIDENCE_LOW_MAX = 2
CONFIDENCE_MEDIUM_MAX = 5
HALF_LIFE_DAYS = 21

def calculate_recency_weight(days_ago: float) -> float:
    """Exponential decay: weight = 0.5 ^ (days_ago / 21)"""
    if days_ago < 0:
        days_ago = 0
    return math.pow(0.5, days_ago / HALF_LIFE_DAYS)

async def recompute_student_readiness(db: AsyncSession, user_id: str):
    logger.info(f"Recomputing student readiness for user {user_id}")
    
    # 1. Fetch all user sessions and their evaluations
    # (Since this is a lightweight join, we can fetch all or just evaluations)
    res = await db.execute(
        select(InterviewEvaluation, InterviewSession)
        .join(InterviewSession, InterviewEvaluation.session_id == InterviewSession.id)
        .filter(InterviewSession.user_id == user_id)
        .order_by(InterviewEvaluation.generated_at.asc())
    )
    records = res.all()
    
    # 2. Base metrics
    total_sessions = len(records)
    
    if total_sessions == 0:
        # Clear or create empty cache
        cache = await _get_or_create_cache(db, user_id)
        cache.overall_readiness = None
        cache.overall_confidence = None
        cache.per_company = []
        cache.weak_areas = []
        cache.recommended_today = None
        # Keep streak_days as is or compute
        await db.commit()
        return

    now = datetime.datetime.utcnow()
    
    # 3. Overall Readiness (Recency Weighted)
    total_weighted_score = 0.0
    total_weight = 0.0
    
    topic_history = {} # topic -> list of dicts {score, days_ago}
    company_sessions = {} # company_id -> list of records
    
    last_session_time = None
    
    for eval_obj, session_obj in records:
        if not eval_obj.generated_at:
            continue
            
        days_ago = (now - eval_obj.generated_at).total_seconds() / 86400.0
        weight = calculate_recency_weight(days_ago)
        
        total_weighted_score += (eval_obj.overall_score or 0) * weight
        total_weight += weight
        
        # Track for weak areas trend
        for topic_name, topic_data in eval_obj.dimensions.items():
            if topic_name not in topic_history:
                topic_history[topic_name] = []
            topic_history[topic_name].append({"score": topic_data.get("score", 0), "days_ago": days_ago})
            
        # Track for company readiness
        comp = session_obj.company_id
        if comp:
            if comp not in company_sessions:
                company_sessions[comp] = []
            company_sessions[comp].append((eval_obj, days_ago))
            
        if last_session_time is None or eval_obj.generated_at > last_session_time:
            last_session_time = eval_obj.generated_at

    overall_readiness = (total_weighted_score / total_weight) if total_weight > 0 else 0
    overall_readiness = round(overall_readiness, 1)
    
    # Confidence Band
    if total_sessions <= CONFIDENCE_LOW_MAX:
        overall_confidence = "low"
    elif total_sessions <= CONFIDENCE_MEDIUM_MAX:
        overall_confidence = "medium"
    else:
        overall_confidence = "high"
        
    # 4. Per-Company Readiness
    # Get user's tracked companies
    comp_res = await db.execute(select(UserTargetCompany).filter(UserTargetCompany.user_id == user_id))
    tracked_companies = [c.company_id for c in comp_res.scalars().all()]
    
    per_company = []
    # Merge tracked companies and any organically interviewed companies
    all_companies = set(tracked_companies + list(company_sessions.keys()))
    
    for comp in all_companies:
        sessions = company_sessions.get(comp, [])
        c_count = len(sessions)
        if c_count == 0:
            per_company.append({
                "company_id": comp,
                "readiness": None,
                "confidence": "none",
                "sessions_counted": 0,
                "last_session_at": None
            })
            continue
            
        c_weight = 0.0
        c_score = 0.0
        c_last = None
        for (e, days) in sessions:
            w = calculate_recency_weight(days)
            c_score += (e.overall_score or 0) * w
            c_weight += w
            if c_last is None or (e.generated_at and e.generated_at > c_last):
                c_last = e.generated_at
                
        c_readiness = round(c_score / c_weight, 1) if c_weight > 0 else 0
        
        if c_count <= CONFIDENCE_LOW_MAX:
            c_conf = "low"
        elif c_count <= CONFIDENCE_MEDIUM_MAX:
            c_conf = "medium"
        else:
            c_conf = "high"
            
        per_company.append({
            "company_id": comp,
            "readiness": c_readiness,
            "confidence": c_conf,
            "sessions_counted": c_count,
            "last_session_at": c_last.isoformat() if c_last else None
        })
        
    # 5. Weak Area Trends
    weak_areas_out = []
    for topic, history in topic_history.items():
        count = len(history)
        if count < 2:
            trend = "insufficient_data"
            current_score = history[0]["score"] if count > 0 else 0
        else:
            # Simple trend: compare average of most recent half vs older half
            # (history is chronologically ordered because query is asc)
            mid = count // 2
            older = history[:mid]
            newer = history[mid:]
            avg_older = sum(x["score"] for x in older) / len(older)
            avg_newer = sum(x["score"] for x in newer) / len(newer)
            
            if avg_newer > avg_older + 5:
                trend = "improving"
            elif avg_newer < avg_older - 5:
                trend = "declining"
            else:
                trend = "flat"
            current_score = history[-1]["score"]
            
        weak_areas_out.append({
            "topic": topic,
            "current_score": current_score,
            "trend": trend,
            "sessions_counted": count
        })
    
    # Sort weak areas by lowest current score
    weak_areas_out = sorted(weak_areas_out, key=lambda x: x["current_score"])
    
    # 6. Recommended Today
    recommended_today = None
    days_since_last = (now - last_session_time).days if last_session_time else 999
    
    # Rule 1: Target company with low/no coverage & no recent practice
    # Find tracked companies with no practice or low confidence
    neglected_company = None
    for c in per_company:
        if c["company_id"] in tracked_companies:
            if c["confidence"] in ["none", "low"]:
                neglected_company = c["company_id"]
                break
                
    if neglected_company and days_since_last > 2:
        recommended_today = {
            "type": "company_practice",
            "target": neglected_company,
            "reason": f"You haven't practiced enough for {neglected_company} yet. Build your confidence with a focused session."
        }
    else:
        # Rule 2: Declining or flat weak area
        declining_area = next((w for w in weak_areas_out if w["trend"] == "declining"), None)
        flat_area = next((w for w in weak_areas_out if w["trend"] == "flat"), None)
        
        target_area = declining_area or flat_area
        if target_area:
            reason = f"Your {target_area['topic']} score is declining." if target_area["trend"] == "declining" else f"Your {target_area['topic']} score has plateaued. Try a focused drill."
            recommended_today = {
                "type": "topic_drill",
                "target": target_area["topic"],
                "reason": reason
            }
        else:
            # Rule 3: Maintain streak if > N days
            if days_since_last > 3:
                recommended_today = {
                    "type": "general_practice",
                    "target": "any",
                    "reason": "It's been a few days since your last session. Keep your momentum going!"
                }
            else:
                # Rule 4: Lowest readiness company
                lowest_company = min([c for c in per_company if c["readiness"] is not None], key=lambda x: x["readiness"], default=None)
                if lowest_company:
                    recommended_today = {
                        "type": "company_practice",
                        "target": lowest_company["company_id"],
                        "reason": f"Your readiness for {lowest_company['company_id']} is currently your lowest. Let's bring it up."
                    }
                else:
                    recommended_today = {
                        "type": "general_practice",
                        "target": "any",
                        "reason": "You're doing great! Keep up the general practice."
                    }
    
    # Update cache
    cache = await _get_or_create_cache(db, user_id)
    cache.overall_readiness = overall_readiness
    cache.overall_confidence = overall_confidence
    cache.per_company = per_company
    cache.weak_areas = weak_areas_out
    cache.recommended_today = recommended_today
    cache.streak_days = _compute_streak(records, now)
    
    await db.commit()
    logger.info(f"Student readiness cache updated for user {user_id}: score={overall_readiness} ({overall_confidence})")


async def _get_or_create_cache(db: AsyncSession, user_id: str) -> StudentReadinessCache:
    res = await db.execute(select(StudentReadinessCache).filter(StudentReadinessCache.user_id == user_id))
    cache = res.scalars().first()
    if not cache:
        cache = StudentReadinessCache(user_id=user_id)
        db.add(cache)
    return cache

def _compute_streak(records, now: datetime.datetime) -> int:
    # A simple streak: days in a row with a session
    if not records:
        return 0
    # Group by date
    dates = sorted(list(set(r[0].generated_at.date() for r in records if r[0].generated_at)), reverse=True)
    if not dates:
        return 0
        
    streak = 0
    current_date = now.date()
    
    # If the last session was today or yesterday, streak is alive
    if dates[0] == current_date or dates[0] == current_date - datetime.timedelta(days=1):
        check_date = dates[0]
        for d in dates:
            if d == check_date:
                streak += 1
                check_date -= datetime.timedelta(days=1)
            else:
                break
    return streak
