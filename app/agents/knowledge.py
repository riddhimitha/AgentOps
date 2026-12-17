"""Knowledge retrieval agent (RAG): searches company documentation."""

import logging

from app.agents.workflow import AgentState
from app.rag.ingest import search_knowledge

logger = logging.getLogger("agentops")


def knowledge_agent(state: AgentState) -> AgentState:
    """Retrieve relevant knowledge base documents for the ticket."""
    query = f"{state['title']} {state['description']} category={state.get('category')}"
    try:
        results = search_knowledge(query, top_k=5)
        docs = [doc for doc, _meta, _score in results]
        state["retrieved_docs"] = docs
        state["status"] = "retrieved"
        state["current_step"] = "knowledge_retrieval"
        state["audit_trail"].append(
            {
                "step": "knowledge_retrieval",
                "actor": "knowledge_agent",
                "action": "retrieved",
                "details": f"{len(docs)} documents retrieved",
            }
        )
        logger.info("Retrieved %d documents for ticket %s", len(docs), state["ticket_id"])
    except Exception as exc:  # noqa: BLE001
        logger.exception("Knowledge retrieval failed for ticket %s", state["ticket_id"])
        state["retrieved_docs"] = []
        state["error"] = str(exc)

    return state
