import json
import logging
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.evaluation import InterviewEvaluation
from app.models.placeholders import InterviewSession
from app.models.interview_turn import InterviewTurn
from app.core.ai_gateway import AIGateway

logger = logging.getLogger(__name__)

WEIGHTS = {
    "technical_correctness": 0.20,
    "conceptual_depth": 0.15,
    "problem_solving": 0.15,
    "communication": 0.10,
    "clarity": 0.10,
    "relevance": 0.10,
    "confidence": 0.05,
    "structure": 0.05,
    "project_ownership": 0.05,
    "follow_up_handling": 0.05,
}

EVALUATION_SCHEMA = {
    "type": "object",
    "properties": {
        "dimensions": {
            "type": "object",
            "properties": {k: {
                "type": "object",
                "properties": {
                    "score": {"type": "integer"},
                    "rationale": {"type": "string"}
                },
                "required": ["score", "rationale"]
            } for k in WEIGHTS.keys()},
            "required": list(WEIGHTS.keys())
        },
        "missing_concepts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "concept": {"type": "string"},
                    "topic": {"type": "string"},
                    "question_id": {"type": "string"}
                },
                "required": ["concept", "topic", "question_id"]
            }
        },
        "strengths": {
            "type": "array",
            "items": {"type": "string"}
        },
        "weak_areas": {
            "type": "array",
            "items": {"type": "string"}
        },
        "interviewer_notes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "candidate_claim": {"type": "string"},
                    "verification": {"type": ["string", "null"]},
                    "result": {"type": "string"},
                    "concern": {"type": ["string", "null"]},
                    "positive": {"type": ["string", "null"]},
                    "question_id": {"type": "string"}
                },
                "required": ["candidate_claim", "result", "question_id"]
            }
        }
    },
    "required": ["dimensions", "missing_concepts", "strengths", "weak_areas", "interviewer_notes"]
}

async def evaluate_interview_session(db: AsyncSession, session_id: str):
    try:
        # Get session
        res = await db.execute(select(InterviewSession).filter(InterviewSession.id == session_id))
        session = res.scalars().first()
        if not session:
            logger.error(f"Session {session_id} not found for evaluation.")
            return

        # Check if evaluation already exists
        res = await db.execute(select(InterviewEvaluation).filter(InterviewEvaluation.session_id == session_id))
        if res.scalars().first():
            logger.info(f"Evaluation for {session_id} already exists.")
            return

        # Get transcript
        res = await db.execute(select(InterviewTurn).filter(InterviewTurn.session_id == session_id).order_by(InterviewTurn.turn_number))
        turns = res.scalars().all()
        
        if not turns:
            logger.warning(f"No turns found for session {session_id}")
            return

        # Build transcript and valid question_ids
        valid_question_ids = set()
        transcript_text = ""
        questions_asked = []
        
        for turn in turns:
            valid_question_ids.add(turn.id)
            transcript_text += f"Interviewer: {turn.ai_message}\nCandidate: {turn.user_message}\n\n"
            questions_asked.append({
                "id": turn.id,
                "text": turn.ai_message
            })
            
        # Completeness logic
        # For simplicity in this mock DB, we check session status or assume from elapsed
        completeness = "complete"
        if getattr(session, 'status', '') == "ended_early_technical":
            completeness = "ended_early_technical"
            if len(turns) < 3:
                # Barely any signal
                evaluation = InterviewEvaluation(
                    session_id=session_id,
                    overall_score=0,
                    dimensions={},
                    missing_concepts=[],
                    strengths=[],
                    weak_areas=[],
                    interviewer_notes=[],
                    completeness="ended_early_technical_insufficient_data"
                )
                db.add(evaluation)
                await db.commit()
                return
        elif getattr(session, 'status', '') == "ended_early_time_budget":
            completeness = "ended_early_time_budget"

        # Ask AIGateway
        gateway = AIGateway(user_id=session.user_id if hasattr(session, 'user_id') else None)
        prompt = f"""
        You are a senior technical interviewer performing a post-interview evaluation.
        Review the entire transcript and provide a structured evaluation.
        
        IMPORTANT: Every `question_id` you reference in `missing_concepts` or `interviewer_notes` MUST be exactly one of the IDs listed below. Do NOT invent IDs.
        
        Questions Asked:
        {json.dumps(questions_asked, indent=2)}
        
        Transcript:
        {transcript_text}
        """
        
        response_text = await gateway.generate(
            prompt,
            temperature=0.2,
            task_type="evaluation",
            response_schema=EVALUATION_SCHEMA
        )
        
        # Parse
        clean_text = response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:-3].strip()
        elif clean_text.startswith("```"):
            clean_text = clean_text[3:-3].strip()
            
        result = json.loads(clean_text)
        
        # Grounding Pass
        missing_concepts = []
        for mc in result.get("missing_concepts", []):
            if mc.get("question_id") in valid_question_ids:
                missing_concepts.append(mc)
            else:
                logger.warning(f"Dropping ungrounded missing concept: {mc}")
                
        interviewer_notes = []
        for n in result.get("interviewer_notes", []):
            if n.get("question_id") in valid_question_ids:
                interviewer_notes.append(n)
            else:
                logger.warning(f"Dropping ungrounded interviewer note: {n}")
                
        # Compute overall score deterministically
        dimensions = result.get("dimensions", {})
        overall_score = 0
        weight_sum = 0
        for dim, weight in WEIGHTS.items():
            if dim in dimensions:
                overall_score += dimensions[dim].get("score", 0) * weight
                weight_sum += weight
                
        if weight_sum > 0:
            overall_score = round(overall_score / weight_sum)
        else:
            overall_score = 0
            
        evaluation = InterviewEvaluation(
            session_id=session_id,
            overall_score=overall_score,
            dimensions=dimensions,
            missing_concepts=missing_concepts,
            strengths=result.get("strengths", []),
            weak_areas=result.get("weak_areas", []),
            interviewer_notes=interviewer_notes,
            completeness=completeness
        )
        
        db.add(evaluation)
        await db.commit()
        
        # Phase 9: Trigger analytics recompute
        try:
            from app.services.evaluation.analytics import recompute_student_readiness
            await recompute_student_readiness(db, session.user_id)
        except Exception as e:
            logger.error(f"Failed to recompute analytics for {session.user_id}: {e}")
        
    except Exception as e:
        logger.error(f"Evaluation failed for session {session_id}: {e}")
        # In a real system, update a status flag to failed.
