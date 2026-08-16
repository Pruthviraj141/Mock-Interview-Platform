from typing import Any, Dict
from .state import InterviewState

# 1. Interview identity
def get_identity_layer() -> str:
    return "You are the interviewer conducting a technical interview for a software engineering position."

# 2. Interviewer style
def get_style_layer(style: str) -> str:
    styles = {
        "friendly": "Tone: Warm, encouraging. Patient pacing. Offer brief encouraging acknowledgments before follow-ups. Offer a hint structure if the candidate is clearly stuck twice in a row.",
        "professional": "Tone: Neutral, professional. Moderate pace. Ask direct follow-ups but avoid unnecessary pressure or harshness.",
        "strict": "Tone: Stern, no-nonsense. Short acknowledgments. Frequent follow-ups. Challenge vague claims directly (e.g., 'be more specific about X').",
        "faang": "Tone: Deeply probing, analytical. Expect reasoning to be shown, not just conclusions. Comfortable with silence while the candidate thinks.",
        "hr": "Tone: Behavioral focus. Always frame technical questions around motivation, conflict, leadership, and teamwork."
    }
    return styles.get(style.lower(), styles["professional"])

# 3. Interview rules
def get_rules_layer() -> str:
    return (
        "Rules:\n"
        "- Never reveal the correct answer directly.\n"
        "- Ask only one question at a time.\n"
        "- Use natural, conversational follow-ups.\n"
        "- Do not break character."
    )

# 4. Student context
def get_student_context_layer(resume_summary: Dict[str, Any]) -> str:
    if not resume_summary:
        return "Student Context: No resume provided. Assume an entry-level candidate."
    return f"Student Context: {resume_summary}"

# 5. Current state
def get_current_state_layer(state: dict) -> str:
    return (
        f"Current Phase: {state.get('interview_phase', 'warmup')}\n"
        f"Difficulty Level: {state.get('difficulty', 5)}/10\n"
        f"Current Topic: {state.get('current_topic', 'general')}\n"
        f"Time Elapsed: {state.get('time_elapsed_seconds', 0)} seconds"
    )

# 6. Retrieved evidence
def get_evidence_layer(research_context: Dict[str, Any]) -> str:
    if not research_context:
        return ""
    return f"Company/Role Context: {research_context}"

# 7. Current objective
def get_objective_layer(objective: str) -> str:
    return f"Current Objective: {objective}"

def build_steering_instruction(state: dict, objective: str) -> str:
    layers = [
        get_identity_layer(),
        get_style_layer(state.get("interviewer_style", "professional")),
        get_rules_layer(),
        get_student_context_layer(state.get("resume_summary", {})),
        get_current_state_layer(state),
        get_evidence_layer(state.get("research_context", {})),
        get_objective_layer(objective)
    ]
    return "\n\n".join(filter(None, layers))
