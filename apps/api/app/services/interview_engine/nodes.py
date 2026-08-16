import json
import logging
from typing import Dict, Any, cast
from app.core.ai_gateway import AIGateway
from .state import InterviewState

logger = logging.getLogger(__name__)

# Basic Fixture Bank
QUESTION_BANK = {
    "warmup": [
        "How are you doing today?",
        "Can you introduce yourself briefly?"
    ],
    "core_technical": {
        "DSA": [
            "Explain the difference between an Array and a Linked List.", # diff 1
            "How would you detect a cycle in a linked list?", # diff 5
            "Explain the A* search algorithm." # diff 9
        ],
        "DBMS": [
            "What is a primary key?", # diff 1
            "Explain ACID properties.", # diff 5
            "How does MVCC work in PostgreSQL?" # diff 9
        ]
    },
    "deep_technical": [
        "Design a rate limiter for a distributed system.",
        "How would you optimize a database query that is scanning millions of rows?"
    ],
    "project_questions": [
        "I see you worked on a project using React. What was the most challenging part?"
    ],
    "role_specific": [
        "Why do you want to work as a Software Engineer at this company?"
    ],
    "behavioral": [
        "Tell me about a time you had a conflict with a teammate."
    ],
    "closing": [
        "Do you have any questions for me before we wrap up?"
    ]
}

def get_fixture_question(phase: str, topic: str, difficulty: int) -> str:
    # A simple mock logic to pick from the fixture bank
    if phase == "warmup":
        return QUESTION_BANK["warmup"][0]
    if phase == "core_technical":
        topics = QUESTION_BANK["core_technical"]
        topic_list = topics.get(topic, topics["DSA"])
        idx = min(len(topic_list)-1, max(0, (difficulty // 3) - 1))
        return topic_list[idx]
    if phase in QUESTION_BANK:
        return QUESTION_BANK[phase][0]
    return "What else can you tell me?"

async def evaluate_turn(state: InterviewState) -> Dict[str, Any]:
    # This node evaluates the last answer.
    # If no answers yet, just pass
    if not state["answers"]:
        return {"evaluation": None}
    
    last_answer = state["answers"][-1]
    
    prompt = f"""
    Evaluate the following candidate answer for an interview.
    Question: {last_answer.get('question_text')}
    Candidate Answer: {last_answer.get('transcript')}
    
    Output JSON exactly matching:
    {{
      "quality": "excellent | good | weak | very_weak",
      "reasoning": "one sentence",
      "concept_gap": "string or null"
    }}
    """
    
    response_schema = {
        "type": "object",
        "properties": {
            "quality": {"type": "string", "enum": ["excellent", "good", "weak", "very_weak"]},
            "reasoning": {"type": "string"},
            "concept_gap": {"type": ["string", "null"]}
        },
        "required": ["quality", "reasoning", "concept_gap"]
    }
    
    gateway = AIGateway()
    response_text = await gateway.generate(prompt, temperature=0.2, task_type="realtime_reasoning", response_schema=response_schema)
    
    try:
        # Strip code fences if present
        clean_text = response_text.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:-3].strip()
        elif clean_text.startswith("```"):
            clean_text = clean_text[3:-3].strip()
            
        evaluation = json.loads(clean_text)
    except Exception as e:
        logger.error(f"Failed to parse evaluation: {e} - Response: {response_text}")
        evaluation = {"quality": "good", "reasoning": "Fallback evaluation", "concept_gap": None}
        
    return {"last_evaluation": evaluation}

def update_state_after_eval(state: InterviewState, evaluation: dict) -> dict:
    if not evaluation:
        return {}
    
    quality = evaluation.get("quality", "good")
    difficulty = state.get("difficulty", 5)
    current_topic = state.get("current_topic", "general")
    
    weak_topics = list(state.get("weak_topics", []))
    strong_topics = list(state.get("strong_topics", []))
    
    if quality == "excellent":
        difficulty = min(10, difficulty + 2)
        if current_topic not in strong_topics:
            strong_topics.append(current_topic)
    elif quality == "good":
        difficulty = min(10, difficulty + 1)
    elif quality == "weak":
        pass # Hold difficulty
    elif quality == "very_weak":
        difficulty = max(1, difficulty - 2)
        if current_topic not in weak_topics:
            weak_topics.append(current_topic)
            
    return {
        "difficulty": difficulty,
        "weak_topics": weak_topics,
        "strong_topics": strong_topics
    }

async def select_question(state: InterviewState) -> Dict[str, Any]:
    phase = state.get("interview_phase", "warmup")
    topic = state.get("current_topic", "DSA")
    difficulty = state.get("difficulty", 5)
    
    question = ""
    resume_id = state.get("resume_id")
    
    if resume_id and (phase == "resume_check" or phase == "project_questions"):
        # Use ResumeAgent for grounded questions
        from app.database import AsyncSessionLocal
        from app.services.interview_engine.resume_agent import ResumeAgent
        
        async with AsyncSessionLocal() as db_session:
            agent = ResumeAgent(db_session, resume_id)
            if phase == "resume_check":
                question = await agent.generate_verification_question()
            elif phase == "project_questions":
                question = await agent.generate_project_question(topic)
                
    elif phase == "role_specific":
        company_id = state.get("company_id")
        role = state.get("role")
        if company_id and role:
            from app.database import AsyncSessionLocal
            from app.models.company import CompanyProfile
            from app.core.ai_gateway import AIGateway
            
            async with AsyncSessionLocal() as db_session:
                from sqlalchemy.future import select
                result = await db_session.execute(
                    select(CompanyProfile).filter(CompanyProfile.company_id == company_id, CompanyProfile.role == role)
                )
                profile = result.scalars().first()
                
                if profile and profile.common_topics:
                    # Pick a topic that hasn't been covered
                    topic_data = profile.common_topics[0]
                    t_name = topic_data.get("topic", "")
                    prov = topic_data.get("provenance", "Unknown")
                    
                    if prov != "Unknown":
                        gateway = AIGateway()
                        prompt = f"""
                        You are a hiring manager interviewing a candidate for {role}.
                        We have the following intelligence about this company's interview process for this topic:
                        Topic: {t_name}
                        Provenance: {prov}
                        
                        If provenance is 'Inferred', you must phrase the question tentatively (e.g., "Candidates have reported that you might be asked about...", or "I've heard you use...").
                        If provenance is 'Verified' or 'Reported', you can ask it directly as a standard interview question.
                        
                        Generate exactly ONE interview question based on this topic.
                        """
                        try:
                            question = await gateway.generate(prompt, temperature=0.3, task_type="realtime_reasoning")
                        except Exception as e:
                            logger.error(f"Failed to generate company question: {e}")
                            question = get_fixture_question(phase, topic, difficulty)
                    else:
                        question = get_fixture_question(phase, topic, difficulty)
                else:
                    question = get_fixture_question(phase, topic, difficulty)
        else:
            question = get_fixture_question(phase, topic, difficulty)
            
    else:
        # For now, we pull from the fixture bank
        question = get_fixture_question(phase, topic, difficulty)
    
    questions_asked = list(state.get("questions_asked", []))
    questions_asked.append({
        "phase": phase,
        "topic": topic,
        "difficulty": difficulty,
        "text": question
    })
    
    return {"questions_asked": questions_asked, "current_objective": question}

def check_time_budget(state: InterviewState) -> Dict[str, Any]:
    # Check if elapsed > budget. If so, force close.
    elapsed = state.get("time_elapsed_seconds", 0)
    budget = state.get("time_budget_seconds", 1800)
    
    if elapsed > budget:
        return {"interview_phase": "closing", "forced_transition": True}
    return {}

# Phase Nodes (they just represent hitting a phase)
async def node_warmup(state: InterviewState):
    return {"interview_phase": "warmup"}

async def node_resume_check(state: InterviewState):
    return {"interview_phase": "resume_check"}

async def node_core_technical(state: InterviewState):
    return {"interview_phase": "core_technical"}

async def node_deep_technical(state: InterviewState):
    return {"interview_phase": "deep_technical"}

async def node_project_questions(state: InterviewState):
    return {"interview_phase": "project_questions"}

async def node_role_specific(state: InterviewState):
    return {"interview_phase": "role_specific"}

async def node_behavioral(state: InterviewState):
    return {"interview_phase": "behavioral"}

async def node_closing(state: InterviewState):
    return {"interview_phase": "closing"}
