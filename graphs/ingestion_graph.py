"""
Graph 1 — Content Ingestion Graph
PDF / URL / Video → VectorStore
"""
from langgraph.graph import StateGraph, END
from state import IQoreState
from nodes.content_nodes import (
    detect_content_type,
    extract_pdf,
    extract_text_file,
    extract_docx,
    extract_pptx,
    scrape_url,
    extract_video,
    chunk_and_embed,
    extract_topic_concepts,
    save_topic_metadata,
)


def _route_content_type(state: IQoreState) -> str:
    if state.get("error"):
        return "error"
    ctype = state.get("content_type", "url")
    return ctype  # "pdf" | "text" | "markdown" | "url" | "video"


def _route_after_extract(state: IQoreState) -> str:
    if state.get("error"):
        return "error"
    return "chunk_and_embed"


def build_ingestion_graph() -> StateGraph:
    g = StateGraph(IQoreState)

    g.add_node("detect_content_type", detect_content_type)
    g.add_node("extract_pdf", extract_pdf)
    g.add_node("extract_text_file", extract_text_file)
    g.add_node("extract_docx", extract_docx)
    g.add_node("extract_pptx", extract_pptx)
    g.add_node("scrape_url", scrape_url)
    g.add_node("extract_video", extract_video)
    g.add_node("chunk_and_embed", chunk_and_embed)
    g.add_node("extract_topic_concepts", extract_topic_concepts)
    g.add_node("save_topic_metadata", save_topic_metadata)
    g.add_node("error_handler", lambda s: {**s})  # passthrough on error

    g.set_entry_point("detect_content_type")

    g.add_conditional_edges("detect_content_type", _route_content_type, {
        "pdf": "extract_pdf",
        "text": "extract_text_file",
        "markdown": "extract_text_file",
        "docx": "extract_docx",
        "pptx": "extract_pptx",
        "url": "scrape_url",
        "video": "extract_video",
        "error": "error_handler",
    })

    for extract_node in ("extract_pdf", "extract_text_file", "extract_docx", "extract_pptx", "scrape_url", "extract_video"):
        g.add_conditional_edges(extract_node, _route_after_extract, {
            "chunk_and_embed": "chunk_and_embed",
            "error": "error_handler",
        })

    g.add_edge("chunk_and_embed", "extract_topic_concepts")
    g.add_edge("extract_topic_concepts", "save_topic_metadata")
    g.add_edge("save_topic_metadata", END)
    g.add_edge("error_handler", END)

    return g.compile()


ingestion_graph = build_ingestion_graph()
