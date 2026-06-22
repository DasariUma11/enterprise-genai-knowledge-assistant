"""LangGraph orchestration graph for agentic RAG."""

from langgraph.graph import END, StateGraph

from app.agents.rag_agent_nodes import (
    RAGAgentState,
    increment_iteration_step,
    run_planner_step,
    run_reasoner_step,
    run_retriever_step,
    run_validator_step,
)
from app.utils.app_logging import get_logger

logger = get_logger(__name__)


def build_rag_agent_graph():
    """Build the state orchestration graph: Planner → Retriever → Reasoner → Validator."""
    graph = StateGraph(RAGAgentState)

    graph.add_node("planner", run_planner_step)
    graph.add_node("retriever", run_retriever_step)
    graph.add_node("reasoner", run_reasoner_step)
    graph.add_node("validator", run_validator_step)
    graph.add_node("state_incrementer", increment_iteration_step)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "retriever")
    graph.add_edge("retriever", "reasoner")
    graph.add_edge("reasoner", "validator")
    graph.add_edge("validator", "state_incrementer")
    graph.add_edge("state_incrementer", END)

    return graph.compile()


rag_agent_graph = build_rag_agent_graph()


def run_document_qa_query(query: str) -> dict:
    """Execute the full agentic RAG pipeline for a user query."""
    initial_state: RAGAgentState = {
        "query": query,
        "plan": "",
        "retrieved_docs": [],
        "reasoning": "",
        "answer": "",
        "validated": False,
        "validation_notes": "",
        "iteration": 0,
        "sources": [],
    }

    logger.info("Running agent graph for query: %s", query[:100])
    result = rag_agent_graph.invoke(initial_state)

    return {
        "query": query,
        "plan": result.get("plan", ""),
        "answer": result.get("answer", ""),
        "reasoning": result.get("reasoning", ""),
        "sources": result.get("sources", []),
        "validated": result.get("validated", False),
        "validation_notes": result.get("validation_notes", ""),
        "chunks_retrieved": len(result.get("retrieved_docs", [])),
    }
