"""Resolution agent: suggests troubleshooting steps or an approved support action."""

import logging

from app.agents.workflow import AgentState
from app.llm import llm

logger = logging.getLogger("agentops")


def resolution_agent(state: AgentState) -> AgentState:
    """Propose resolution steps and determine whether human approval is required."""
    system_prompt = (
        "You are a Resolution Agent for enterprise IT support. "
        "Given a ticket, its investigation findings, and knowledge documents, "
        "propose concrete troubleshooting steps for the support engineer. "
        "Then decide whether the proposed action is sensitive and requires "
        "human IT approval before execution. Sensitive actions include: "
        "resetting credentials, changing firewall rules, reinstalling software, "
        "modifying system configuration, or escalating infrastructure. "
        "Respond ONLY with a JSON object: "
        '{"steps": "<troubleshooting steps text>", "summary": "<one-line summary>", '
        '"requires_approval": true/false, "resolution_status": "<proposed or resolved>"}.'
    )
    user_prompt = (
        f"Ticket title: {state['title']}\n"
        f"Ticket description: {state['description']}\n"
        f"Category: {state.get('category')}\n"
        f"Priority: {state.get('priority')}\n"
        f"Investigation findings:\n{state.get('investigation_findings')}\n\n"
        f"Relevant knowledge documents:\n" + "\n".join(state.get("retrieved_docs", []))
    )

    try:
        raw = llm.complete(system_prompt, user_prompt)
        data = json.loads(raw)
        state["resolution_steps"] = data.get("steps", "")
        state["resolution_summary"] = data.get("summary", "")
        state["requires_approval"] = bool(data.get("requires_approval", False))
        state["resolution_status"] = data.get("resolution_status", "proposed")
        if state["requires_approval"]:
            state["status"] = "pending_approval"
        else:
            state["status"] = "resolution_proposed"
        state["current_step"] = "resolution"
        state["audit_trail"].append(
            {
                "step": "resolution",
                "actor": "resolution_agent",
                "action": "resolution_proposed",
                "details": f"requires_approval={state['requires_approval']}",
            }
        )
        logger.info(
            "Resolution proposed for ticket %s (approval=%s)",
            state["ticket_id"],
            state["requires_approval"],
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Resolution failed for ticket %s", state["ticket_id"])
        state["resolution_steps"] = f"Resolution fallback due to error: {exc}"
        state["resolution_summary"] = "Unable to generate resolution automatically."
        state["requires_approval"] = True
        state["resolution_status"] = "proposed"
        state["status"] = "pending_approval"
        state["error"] = str(exc)

    return state
