"""
Graph 3 — Tutoring Chat Graph
User message → personalized response → brain map update (optional)
"""
from langgraph.graph import StateGraph, END
from state import IQoreState
from nodes.brain_map_nodes import load_brain_map, persist_brain_map
from nodes.chat_nodes import (
    classify_intent,
    domain_gate,
    retrieve_context,
    generate_response,
    assess_understanding,
    save_chat_history,
    route_intent,
    route_domain,
    route_post_response,
    OFF_TOPIC_RESPONSE,
)


def _off_topic_node(state: IQoreState) -> IQoreState:
    return {**state, "response": OFF_TOPIC_RESPONSE}


def build_chat_graph() -> StateGraph:
    g = StateGraph(IQoreState)

    g.add_node("load_brain_map", load_brain_map)
    g.add_node("classify_intent", classify_intent)
    g.add_node("retrieve_context", retrieve_context)
    g.add_node("generate_response", generate_response)
    g.add_node("assess_understanding", assess_understanding)
    g.add_node("update_brain_map", persist_brain_map)
    g.add_node("save_chat", save_chat_history)
    g.add_node("off_topic", _off_topic_node)

    g.set_entry_point("load_brain_map")
    g.add_edge("load_brain_map", "classify_intent")

    # classify_intent now handles both intent + domain in one LLM call
    g.add_conditional_edges("classify_intent", route_intent, {
        "retrieve": "retrieve_context",
        "off_topic": "off_topic",
        "quiz": END,
    })

    g.add_edge("retrieve_context", "generate_response")
    g.add_edge("generate_response", "assess_understanding")

    # assess_understanding is now a no-op — always goes to save_chat
    g.add_conditional_edges("assess_understanding", route_post_response, {
        "update_brain_map": "update_brain_map",
        "save_chat": "save_chat",
    })

    g.add_edge("update_brain_map", "save_chat")
    g.add_edge("save_chat", END)
    g.add_edge("off_topic", END)

    return g.compile()


chat_graph = build_chat_graph()
