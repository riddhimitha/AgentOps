"""Investigation agent: identifies possible causes for the issue."""

import logging

from app.agents.workflow import AgentState
from app.llm import llm

logger = logging.getLogger("agentops")


def investigation_agent(state: AgentState) -> AgentState:
    """Investigate possible causes using classification + retrieved knowledge."""
    context_docs = "\n".join(state.get("retrieved_docs", []))
    system_prompt = (
        "You are an Investigation Agent for enterprise IT support. "
        "Given a classified ticket and relevant knowledge base documents, "
        "identify the most likely causes of the issue. "
        "Provide a concise, bulleted list of possible causes and a recommended "
        "next investigative step. Do not suggest sensitive actions that require "
        "admin approval here."
    )
    user_prompt = (
        f"Ticket title: {state['title']}\n"
        f"Ticket description: {state['description']}\n"
        f"Category: {state.get('category')}\n"
        f"Priority: {state.get('priority')}\n"
        f"Reasoning: {state.get('classification_reasoning')}\n\n"
        f"Relevant knowledge documents:\n{context_docs or '(none available)'}"
    )

    try:
        findings = llm.complete(system_prompt, user_prompt)
        state["investigation_findings"] = findings
        state["status"] = "investigating"
        state["current_step"] = "investigation"
        state["audit_trail"].append(
            {
                "step": "investigation",
                "actor": "investigation_agent",
                "action": "investigated",
                "details": "possible causes identified",
            }
        )
        logger.info("Investigation complete for ticket %s", state["ticket_id"])
    except Exception as exc:  # noqa: BLE001
        logger.exception("Investigation failed for ticket %s", state["ticket_id"])
        state["investigation_findings"] = f"Investigation fallback due to error: {exc}"
        state["error"] = str(exc)

    return state
