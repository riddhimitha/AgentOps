"""LangGraph multi-agent workflow definition.

The workflow models the IT incident resolution process:

    intake -> classify -> retrieve -> investigate -> resolve -> [approval gate] -> audit -> end

When a resolution requires human approval, the graph pauses at the approval
interrupt until an IT approver submits a decision through the API. Resuming is
done by updating the checkpoint state with the approver's decision and
re-invoking the graph with the same thread_id.
"""

import logging
from typing import Literal, Optional

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from typing_extensions import TypedDict

from app.agents.approval import human_approval_node
from app.agents.audit import audit_agent
from app.agents.classification import classification_agent
from app.agents.investigation import investigation_agent
from app.agents.knowledge import knowledge_agent
from app.agents.resolution import resolution_agent

logger = logging.getLogger("agentops")


class AgentState(TypedDict, total=False):
    ticket_id: str
    title: str
    description: str
    employee_email: Optional[str]
    category: Optional[str]
    priority: Optional[str]
    status: str
    classification_reasoning: Optional[str]
    retrieved_docs: list[str]
    investigation_findings: Optional[str]
    resolution_steps: Optional[str]
    resolution_summary: Optional[str]
    requires_approval: bool
    approved_by: Optional[str]
    approved_at: Optional[str]
    resolution_status: Optional[str]
    error: Optional[str]
    current_step: str
    audit_trail: list[dict]


def _route_after_resolution(state: AgentState) -> Literal["approval", "audit"]:
    # Route to the human approval gate only when a sensitive action is proposed
    # and no approver decision has been recorded yet.
    if state.get("requires_approval") and not state.get("approved_by"):
        return "approval"
    return "audit"


def _route_after_approval(state: AgentState) -> Literal["audit", "__end__"]:
    # After the approval node completes (either already approved, or resumed
    # after interrupt with an approver decision), proceed to audit.
    return "audit"


def build_workflow():
    workflow = StateGraph(AgentState)

    workflow.add_node("classify", classification_agent)
    workflow.add_node("retrieve", knowledge_agent)
    workflow.add_node("investigate", investigation_agent)
    workflow.add_node("resolve", resolution_agent)
    workflow.add_node("approval", human_approval_node)
    workflow.add_node("audit", audit_agent)

    workflow.set_entry_point("classify")
    workflow.add_edge("classify", "retrieve")
    workflow.add_edge("retrieve", "investigate")
    workflow.add_edge("investigate", "resolve")
    workflow.add_conditional_edges(
        "resolve",
        _route_after_resolution,
        {"approval": "approval", "audit": "audit"},
    )
    workflow.add_conditional_edges(
        "approval",
        _route_after_approval,
        {"audit": "audit", "__end__": END},
    )
    workflow.add_edge("audit", END)

    checkpointer = MemorySaver()
    return workflow.compile(checkpointer=checkpointer)


workflow = build_workflow()
