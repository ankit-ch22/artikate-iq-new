"""
Graph 2 — Adaptive Learning (Quiz) Graph
Brain map → questions → evaluate → update brain map → loop/end
"""
from langgraph.graph import StateGraph, END
from state import IQoreState
from nodes.brain_map_nodes import load_brain_map, persist_brain_map
from nodes.quiz_nodes import (
    identify_weak_dims,
    generate_question,
    evaluate_answer,
    decide_next,
    generate_session_summary,
    route_quiz,
)


def build_learning_graph() -> StateGraph:
    g = StateGraph(IQoreState)

    g.add_node("load_brain_map", load_brain_map)
    g.add_node("identify_weak_dims", identify_weak_dims)
    g.add_node("generate_question", generate_question)
    g.add_node("evaluate_answer", evaluate_answer)
    g.add_node("decide_next", decide_next)
    g.add_node("session_summary", generate_session_summary)
    g.add_node("persist_brain_map", persist_brain_map)

    g.set_entry_point("load_brain_map")
    g.add_edge("load_brain_map", "identify_weak_dims")
    g.add_edge("identify_weak_dims", "generate_question")

    # After generating question graph pauses — answer is injected via API
    # evaluate_answer is called when user submits answer
    g.add_edge("generate_question", END)  # pause for user input

    g.add_edge("evaluate_answer", "decide_next")

    g.add_conditional_edges("decide_next", route_quiz, {
        "next_question": "generate_question",
        "session_summary": "session_summary",
        "completion_report": "session_summary",
    })

    g.add_edge("session_summary", "persist_brain_map")
    g.add_edge("persist_brain_map", END)

    return g.compile()


# Two entry points exposed to API layer:
# 1. start_quiz_graph  — runs load_brain_map → generate_question
# 2. answer_quiz_graph — runs evaluate_answer → decide_next → ...

def build_start_quiz_graph() -> StateGraph:
    """Subgraph: initial question generation."""
    g = StateGraph(IQoreState)
    g.add_node("load_brain_map", load_brain_map)
    g.add_node("identify_weak_dims", identify_weak_dims)
    g.add_node("generate_question", generate_question)
    g.set_entry_point("load_brain_map")
    g.add_edge("load_brain_map", "identify_weak_dims")
    g.add_edge("identify_weak_dims", "generate_question")
    g.add_edge("generate_question", END)
    return g.compile()


def build_answer_quiz_graph() -> StateGraph:
    """Subgraph: answer evaluation + next question or summary."""
    g = StateGraph(IQoreState)
    g.add_node("evaluate_answer", evaluate_answer)
    g.add_node("decide_next", decide_next)
    g.add_node("generate_question", generate_question)
    g.add_node("session_summary", generate_session_summary)
    g.add_node("persist_brain_map", persist_brain_map)
    g.set_entry_point("evaluate_answer")
    g.add_edge("evaluate_answer", "decide_next")
    g.add_conditional_edges("decide_next", route_quiz, {
        "next_question": "generate_question",
        "session_summary": "session_summary",
        "completion_report": "session_summary",
    })
    g.add_edge("generate_question", END)
    g.add_edge("session_summary", "persist_brain_map")
    g.add_edge("persist_brain_map", END)
    return g.compile()


start_quiz_graph = build_start_quiz_graph()
answer_quiz_graph = build_answer_quiz_graph()
