from typing import TypedDict, List, Dict, Any, Optional

class InterviewState(TypedDict):
    session_id: str
    student_id: str
    resume_summary: Dict[str, Any]
    company: str
    role: str
    interviewer_style: str
    interview_phase: str
    current_topic: str
    difficulty: int
    questions_asked: List[Dict[str, Any]]
    answers: List[Dict[str, Any]]
    weak_topics: List[str]
    strong_topics: List[str]
    research_context: Dict[str, Any]
    time_elapsed_seconds: int
    time_budget_seconds: int
    interviewer_notes: List[str]
