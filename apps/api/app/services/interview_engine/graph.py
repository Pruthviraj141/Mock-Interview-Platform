import logging
from typing import Any
from langgraph.graph import StateGraph, START, END
from .state import InterviewState
from .nodes import (
    evaluate_turn, update_state_after_eval, select_question, check_time_budget,
    node_warmup, node_resume_check, node_core_technical, node_deep_technical,
    node_project_questions, node_role_specific, node_behavioral, node_closing
)

logger = logging.getLogger(__name__)

def build_interview_graph() -> StateGraph:
    builder = StateGraph(InterviewState)
    
    # Add nodes
    builder.add_node("evaluate", evaluate_turn_node)
    builder.add_node("select", select_question_node)
    
    # Phase nodes
    builder.add_node("warmup", node_warmup)
    builder.add_node("resume_check", node_resume_check)
    builder.add_node("core_technical", node_core_technical)
    builder.add_node("deep_technical", node_deep_technical)
    builder.add_node("project_questions", node_project_questions)
    builder.add_node("role_specific", node_role_specific)
    builder.add_node("behavioral", node_behavioral)
    builder.add_node("closing", node_closing)
    
    # Define routing logic
    def route_start(state: InterviewState) -> str:
        # If there's an answer that hasn't been evaluated, evaluate it.
        # We can check this by seeing if answers > questions (or just always evaluating)
        # For simplicity, if answers exist, go to evaluate.
        # Actually, evaluate is designed to just process the last answer. 
        # So we can always route START -> evaluate, and if no answers, it skips doing work.
        return "evaluate"

    def route_phase(state: InterviewState) -> str:
        # Time budget check
        time_check = check_time_budget(state)
        if time_check.get("forced_transition"):
            return "closing"
        
        # Simple linear progression for now based on time or questions
        questions = len(state.get("questions_asked", []))
        
        if questions == 0:
            return "warmup"
        elif questions < 2:
            return "resume_check"
        elif questions < 5:
            return "core_technical"
        elif questions < 7:
            return "deep_technical"
        elif questions < 8:
            return "project_questions"
        elif questions < 9:
            return "role_specific"
        elif questions < 11:
            return "behavioral"
        else:
            return "closing"
            
    def post_phase_route(state: InterviewState) -> str:
        if state.get("interview_phase") == "closing" and len(state.get("questions_asked", [])) >= 12:
            return END
        return "select"

    # Add edges
    builder.add_conditional_edges(START, route_start)
    
    # From evaluate, we go to route phase to decide next phase
    builder.add_conditional_edges("evaluate", route_phase)
    
    # From phase nodes, go to select question
    for phase in ["warmup", "resume_check", "core_technical", "deep_technical", 
                  "project_questions", "role_specific", "behavioral"]:
        builder.add_edge(phase, "select")
        
    builder.add_conditional_edges("closing", post_phase_route)
    
    # Select question waits for user input (external interaction)
    builder.add_edge("select", END)

    return builder

# Wrappers for nodes to handle state updates properly
async def evaluate_turn_node(state: InterviewState) -> dict:
    res = await evaluate_turn(state)
    if "last_evaluation" in res:
        updates = update_state_after_eval(state, res["last_evaluation"])
        return updates
    return {}

async def select_question_node(state: InterviewState) -> dict:
    return await select_question(state)

# Compile graph
def get_compiled_graph(checkpointer=None):
    builder = build_interview_graph()
    if checkpointer:
        return builder.compile(checkpointer=checkpointer)
    return builder.compile()
