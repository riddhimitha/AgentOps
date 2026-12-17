"""Main Streamlit dashboard application."""

import streamlit as st

from app.schemas import TicketCreate, TicketResponse

# Configure page
st.set_page_config(
    page_title="AgentOps — AI IT Support",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# API base URL
API_BASE = "http://localhost:8000"


def api_get(endpoint: str):
    import httpx

    with httpx.Client(timeout=30.0) as client:
        resp = client.get(f"{API_BASE}{endpoint}")
        resp.raise_for_status()
        return resp.json()


def api_post(endpoint: str, json_data: dict):
    import httpx

    with httpx.Client(timeout=60.0) as client:
        resp = client.post(f"{API_BASE}{endpoint}", json=json_data)
        if resp.status_code >= 400:
            st.error(f"API Error: {resp.text}")
        resp.raise_for_status()
        return resp.json()


# Session state
if "selected_ticket" not in st.session_state:
    st.session_state.selected_ticket = None
if "tickets" not in st.session_state:
    st.session_state.tickets = []
if "last_error" not in st.session_state:
    st.session_state.last_error = None


def load_tickets():
    try:
        data = api_get("/tickets?limit=50")
        st.session_state.tickets = [TicketResponse(**t) for t in data]
    except Exception as exc:
        st.session_state.last_error = str(exc)


def handle_submit(title: str, description: str, email: str | None):
    try:
        ticket = api_post("/tickets", {"title": title, "description": description, "employee_email": email})
        st.session_state.selected_ticket = TicketResponse(**ticket)
        load_tickets()
        st.rerun()
    except Exception as exc:
        st.session_state.last_error = str(exc)
        st.rerun()


def handle_approve(ticket_id: str, action: str, approver: str, reason: str | None):
    try:
        payload = {"action": action, "approver": approver, "reason": reason}
        ticket = api_post(f"/tickets/{ticket_id}/approve", payload)
        st.session_state.selected_ticket = TicketResponse(**ticket)
        load_tickets()
        st.success(f"Ticket {action}d successfully!")
        st.rerun()
    except Exception as exc:
        st.session_state.last_error = str(exc)
        st.rerun()


def handle_view(ticket: TicketResponse):
    st.session_state.selected_ticket = ticket


# Sidebar
with st.sidebar:
    st.title("🤖 AgentOps")
    st.caption("AI-Powered IT Support Agent")
    st.divider()

    if st.button("🔄 Refresh Tickets", use_container_width=True):
        load_tickets()
        st.rerun()

    st.divider()
    st.subheader("Quick Actions")
    if st.button("📥 Ingest Knowledge Base", use_container_width=True):
        with st.spinner("Ingesting..."):
            try:
                from app.rag.ingest import ingest_directory
                count = ingest_directory("knowledge_base")
                st.success(f"Ingested {count} chunks")
            except Exception as exc:
                st.error(str(exc))

# Main content
if st.session_state.last_error:
    st.error(f"Error: {st.session_state.last_error}")
    st.session_state.last_error = None

# Header
st.title("IT Support & Incident Resolution")
st.caption("Submit tickets, track progress, and approve resolutions")

# Load tickets on first run
if not st.session_state.tickets:
    load_tickets()

# Layout: ticket list on left, detail on right
col_list, col_detail = st.columns([1, 1], gap="large")

with col_list:
    st.subheader("Tickets")
    from streamlit_app.components.ticket_form import render_ticket_form
    from streamlit_app.components.ticket_list import render_ticket_list

    render_ticket_form(handle_submit)
    st.divider()
    render_ticket_list(st.session_state.tickets, handle_view)

with col_detail:
    if st.session_state.selected_ticket:
        ticket = st.session_state.selected_ticket
        try:
            audit_data = api_get(f"/tickets/{ticket.ticket_id}/audit-logs")
            audit_logs = [type("AuditLog", (), a) for a in audit_data]
        except Exception:
            audit_logs = []

        from streamlit_app.components.ticket_list import render_ticket_detail

        render_ticket_detail(ticket, audit_logs, handle_approve)
    else:
        st.info("Select a ticket from the list to view details")
