import asyncio
import json
from langgraph.checkpoint.memory import MemorySaver
from app.services.interview_engine import get_compiled_graph, InterviewState

async def run_scenario(scenario_name: str, answers: list):
    print(f"\n--- Running Scenario: {scenario_name} ---")
    
    # We use MemorySaver for tests
    checkpointer = MemorySaver()
    graph = get_compiled_graph(checkpointer)
    
    config = {"configurable": {"thread_id": "test_thread_1"}}
    
    # Initial state
    initial_state = {
        "session_id": "test_1",
        "student_id": "student_1",
        "resume_summary": {"skills": ["Python", "React"]},
        "company": "Google",
        "role": "SWE",
        "interviewer_style": "professional",
        "interview_phase": "warmup",
        "current_topic": "DSA",
        "difficulty": 5,
        "questions_asked": [],
        "answers": [],
        "weak_topics": [],
        "strong_topics": [],
        "research_context": {},
        "time_elapsed_seconds": 0,
        "time_budget_seconds": 1800,
        "interviewer_notes": []
    }
    
    # Run to first 'select'
    async for event in graph.astream(initial_state, config):
        for k, v in event.items():
            print(f"Graph Node: {k}")
            
    # Now simulate the conversation turns
    for idx, ans_text in enumerate(answers):
        state = graph.get_state(config).values
        last_q = state.get("questions_asked", [])[-1]["text"] if state.get("questions_asked") else "Warmup?"
        
        print(f"\nAI: {last_q}")
        print(f"User: {ans_text}")
        
        # In LangGraph, we can update state via the checkpointer.
        # However, to resume execution, we can just pass the new state fields as input.
        answers_list = state.get("answers", []) + [{
            "question_text": last_q,
            "transcript": ans_text
        }]
        
        # Resume the graph with the new answer
        # Note: In LangGraph, passing input to a graph that hit END (or paused) 
        # resumes it. The input is merged into the state.
        async for event in graph.astream({"answers": answers_list}, config):
            for k, v in event.items():
                print(f"Graph Node: {k}")
                if k == "evaluate":
                    eval_data = v.get("last_evaluation", {})
                    print(f"-> Evaluated Quality: {eval_data.get('quality')}")
                elif k == "select":
                    new_q = v.get("current_objective", "")
                    print(f"-> Selected Question: {new_q}")
        
async def main():
    await run_scenario("All Strong", [
        "Hi, I am ready.",
        "An array is contiguous memory, linked list is scattered nodes.",
        "I would use Floyd's cycle finding algorithm with two pointers.",
        "A* uses a heuristic to find the shortest path efficiently.",
        "A primary key uniquely identifies a record.",
        "ACID stands for Atomicity, Consistency, Isolation, Durability.",
        "MVCC uses snapshots to allow concurrent reads and writes without blocking."
    ])
    
    await run_scenario("All Weak", [
        "Hello",
        "I don't know what an array is.",
        "Pointers?",
        "Never heard of A*",
        "Primary key is like a password?",
        "No idea.",
        "MVCC is a brand of car."
    ])

if __name__ == "__main__":
    asyncio.run(main())
