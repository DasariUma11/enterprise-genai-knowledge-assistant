"""LangGraph RAG agent nodes: planner, retriever, reasoner, validator."""

from typing import Any, Dict, List, TypedDict

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.app_settings import settings
from app.services.chroma_vector_store import chroma_vector_store
from app.utils.app_logging import get_logger
from app.utils.input_validators import contains_unsafe_patterns

logger = get_logger(__name__)


class RAGAgentState(TypedDict):
    query: str
    plan: str
    retrieved_docs: List[Dict]
    reasoning: str
    answer: str
    validated: bool
    validation_notes: str
    iteration: int
    sources: List[str]


def _get_llm() -> ChatGoogleGenerativeAI:
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is not configured. Set it in your .env file.")
    return ChatGoogleGenerativeAI(
        model=settings.llm_model,
        google_api_key=settings.google_api_key,
        temperature=0.2,
    )


def run_planner_step(state: RAGAgentState) -> Dict[str, Any]:
    """Decide retrieval and reasoning steps for the user query."""
    query = state["query"]
    llm = _get_llm()

    prompt = [
        SystemMessage(
            content=(
                "You are a planning agent for an enterprise document Q&A system. "
                "Analyze the user question and outline 2-4 concrete steps to answer it "
                "using retrieved document context. Be concise."
            )
        ),
        HumanMessage(content=f"User question: {query}"),
    ]

    response = llm.invoke(prompt)
    plan = response.content.strip()
    logger.info("Planner produced plan for query: %s", query[:80])

    return {
        "plan": plan,
        "iteration": state.get("iteration", 0) + 1,
    }


def run_retriever_step(state: RAGAgentState) -> Dict[str, Any]:
    """Fetch relevant chunks from the vector knowledge base."""
    query = state["query"]
    docs = chroma_vector_store.similarity_search(query)

    sources = list(
        {doc["metadata"].get("filename", "unknown") for doc in docs}
    )

    logger.info("Retriever found %d chunks from %d sources", len(docs), len(sources))

    return {
        "retrieved_docs": docs,
        "sources": sources,
    }


def run_reasoner_step(state: RAGAgentState) -> Dict[str, Any]:
    """Analyze retrieved context and generate a grounded answer."""
    query = state["query"]
    plan = state.get("plan", "")
    docs = state.get("retrieved_docs", [])
    llm = _get_llm()

    if not docs:
        return {
            "reasoning": "No relevant documents found in the knowledge base.",
            "answer": (
                "I could not find relevant information in the uploaded documents "
                "to answer your question. Please upload related documents and try again."
            ),
        }

    context_blocks = []
    for i, doc in enumerate(docs, 1):
        filename = doc["metadata"].get("filename", "unknown")
        context_blocks.append(f"[Chunk {i} | Source: {filename}]\n{doc['content']}")

    context = "\n\n---\n\n".join(context_blocks)

    prompt = [
        SystemMessage(
            content=(
                "You are an enterprise knowledge assistant. Answer ONLY using the "
                "provided document context. If the context is insufficient, say so clearly. "
                "Do not invent facts. Cite source filenames when possible."
            )
        ),
        HumanMessage(
            content=(
                f"Plan:\n{plan}\n\n"
                f"Question:\n{query}\n\n"
                f"Document Context:\n{context}\n\n"
                "Provide:\n"
                "1) Brief reasoning (how you used the context)\n"
                "2) Final answer"
            )
        ),
    ]

    response = llm.invoke(prompt)
    full_response = response.content.strip()

    if "Final answer" in full_response or "final answer" in full_response.lower():
        parts = full_response.rsplit("Final answer", 1)
        if len(parts) == 2:
            reasoning = parts[0].strip()
            answer = parts[1].strip().lstrip(":").strip()
        else:
            reasoning = full_response
            answer = full_response
    else:
        reasoning = full_response
        answer = full_response

    return {"reasoning": reasoning, "answer": answer}


def run_validator_step(state: RAGAgentState) -> Dict[str, Any]:
    """Validate output for grounding and safety."""
    answer = state.get("answer", "")
    docs = state.get("retrieved_docs", [])
    notes = []

    if not answer.strip():
        notes.append("Empty answer generated.")
        return {"validated": False, "validation_notes": "; ".join(notes)}

    if contains_unsafe_patterns(answer):
        notes.append("Unsafe patterns detected in output.")
        return {"validated": False, "validation_notes": "; ".join(notes)}

    if not docs:
        notes.append("Answer generated without retrieved context.")
        if "could not find" not in answer.lower():
            return {"validated": False, "validation_notes": "; ".join(notes)}

    if len(answer) < 20:
        notes.append("Answer may be too brief.")

    if not notes:
        notes.append("Answer passed validation checks.")

    return {"validated": True, "validation_notes": "; ".join(notes)}


def increment_iteration_step(state: RAGAgentState) -> Dict[str, Any]:
    """Increment iteration counter for observability."""
    return {"iteration": state.get("iteration", 0) + 1}
