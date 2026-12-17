"""Approval node: human-in-the-loop gate for sensitive actions.

Uses LangGraph's interrupt to pause execution until an IT approver submits a
decision through the API. Resuming is done by updating the checkpoint state
with the approver's decision and re-invoking the graph.
"""

import logging
from typing import Optional

try:
    from langgraph.types import interrupt
except Exception:  # pragma: no cover - fallback for older langgraph versions
    from langgraph.graph import interrupt  # type: ignore[no-redef]

from app.agents.workflow import AgentState

logger = logging.getLogger("agentops")


def human_approval_node(state: AgentState) -> AgentState:
    """Pause waiting for a human IT approver, or proceed if already approved."""
    if not state.get("requires_approval"):
        return state

    if state.get("approved_by"):
        state["current_step"] = "human_approval"
        state["audit_trail"].append(
            {
                "step": "human_approval",
                "actor": "human",
                "action": "approved",
                "details": f"approved by {state.get('approved_by')}",
            }
        )
        logger.info("Ticket %s already approved by %s", state["ticket_id"], state.get("approved_by"))
        return state

    # No approval yet: pause the graph here. Execution resumes when the API
    # updates the checkpoint with approved_by and re-invokes the graph.
    interrupt(
        {
            "ticket_id": state["ticket_id"],
            "action": "approve_or_reject",
            "reason": "Sensitive resolution action requires IT approval before execution.",
        }
    )
    # Execution does not continue past interrupt until resumed.
    return state
