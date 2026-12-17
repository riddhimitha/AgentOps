"""Classification agent: categorizes and prioritizes an incoming ticket."""

import json
import logging

from app.agents.workflow import AgentState
from app.llm import llm

logger = logging.getLogger("agentops")


def classification_agent(state: AgentState) -> AgentState:
    """Classify the ticket into a category and priority."""
    system_prompt = (
        "You are a Classification Agent for an enterprise IT support desk. "
        "Given an IT support ticket, classify it into one of these categories: "
        "Network, VPN, Hardware, Software, Access, Other. "
        "Assign a priority: Low, Medium, High, Critical. "
        "Respond ONLY with a JSON object: "
        '{"category": "<category>", "priority": "<priority>", "reasoning": "<short reasoning>"}.'
    )
    user_prompt = (
        f"Ticket title: {state['title']}\n"
        f"Ticket description: {state['description']}\n"
        f"Employee email: {state.get('employee_email') or 'not provided'}"
    )

    try:
        raw = llm.complete(system_prompt, user_prompt)
        data = json.loads(raw)
        state["category"] = data.get("category", "Other")
        state["priority"] = data.get("priority", "Medium")
        state["classification_reasoning"] = data.get("reasoning", "")
        state["status"] = "classified"
        state["current_step"] = "classification"
        state["audit_trail"].append(
            {
                "step": "classification",
                "actor": "classification_agent",
                "action": "classified",
                "details": f"category={state['category']}, priority={state['priority']}",
            }
        )
        logger.info(
            "Classified ticket %s as %s/%s", state["ticket_id"], state["category"], state["priority"]
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Classification failed for ticket %s", state["ticket_id"])
        state["category"] = "Other"
        state["priority"] = "Medium"
        state["classification_reasoning"] = f"Classification fallback due to error: {exc}"
        state["status"] = "classified"
        state["current_step"] = "classification"
        state["error"] = str(exc)

    return state
