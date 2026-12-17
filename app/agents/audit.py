"""Audit and verification agent: records the final outcome."""

import logging

from app.agents.workflow import AgentState

logger = logging.getLogger("agentops")


def audit_agent(state: AgentState) -> AgentState:
    """Record the final resolution outcome and close the ticket."""
    if state.get("status") in {"approved", "resolved"}:
        state["status"] = "resolved"
        state["resolution_status"] = "resolved"
        state["current_step"] = "audit"
    elif state.get("status") == "rejected":
        state["status"] = "rejected"
        state["current_step"] = "audit"
    else:
        state["current_step"] = "audit"

    state["audit_trail"].append(
        {
            "step": "audit",
            "actor": "audit_agent",
            "action": "recorded",
            "details": f"final_status={state.get('status')}, resolution={state.get('resolution_status')}",
        }
    )
    logger.info("Audit recorded for ticket %s: status=%s", state["ticket_id"], state.get("status"))
    return state
