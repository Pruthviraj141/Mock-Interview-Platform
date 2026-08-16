from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.evaluation import InterviewEvaluation
from app.models.placeholders import InterviewSession

router = APIRouter(prefix="/interview", tags=["evaluation"])

@router.get("/{session_id}/results")
async def get_evaluation_results(session_id: str, background_tasks: BackgroundTasks, current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    # Verify session belongs to user
    res = await db.execute(select(InterviewSession).filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id))
    session = res.scalars().first()
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found")
        
    res = await db.execute(select(InterviewEvaluation).filter(InterviewEvaluation.session_id == session_id))
    evaluation = res.scalars().first()
    
    if evaluation:
        return {
            "status": "complete",
            "evaluation": {
                "overall_score": evaluation.overall_score,
                "dimensions": evaluation.dimensions,
                "missing_concepts": evaluation.missing_concepts,
                "strengths": evaluation.strengths,
                "weak_areas": evaluation.weak_areas,
                "interviewer_notes": evaluation.interviewer_notes,
                "completeness": evaluation.completeness,
                "generated_at": evaluation.generated_at
            }
        }
    
    # If session is ended but evaluation doesn't exist, trigger it
    if session.status in ["completed", "ended_early_time_budget", "ended_early_technical"]:
        from app.services.evaluation.engine import evaluate_interview_session
        background_tasks.add_task(evaluate_interview_session, db, session_id)
        return {"status": "evaluating", "message": "Evaluation is currently being generated in the background."}
        
    return {"status": "in_progress", "message": "Interview is still in progress."}
