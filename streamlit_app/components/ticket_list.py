"""Ticket list and detail view component."""

import streamlit as st


def render_ticket_list(tickets, on_select) -> None:
    if not tickets:
        st.info("No tickets found")
        return

    for ticket in tickets:
        with st.container(border=True):
            col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
            with col1:
                st.write(f"**{ticket.ticket_id}** — {ticket.title}")
                st.caption(ticket.description[:100] + ("..." if len(ticket.description) > 100 else ""))
            with col2:
                status_color = _status_color(ticket.status)
                st.markdown(f":{status_color}[**{ticket.status.upper()}**]")
                if ticket.priority:
                    st.caption(f"Priority: {ticket.priority}")
            with col3:
                if ticket.category:
                    st.caption(f"Category: {ticket.category}")
                st.caption(f"Created: {ticket.created_at.strftime('%Y-%m-%d %H:%M')}")
            with col4:
                if st.button("View Details", key=f"view_{ticket.ticket_id}"):
                    on_select(ticket)


def _status_color(status: str) -> str:
    colors = {
        "open": "blue",
        "classified": "blue",
        "investigating": "orange",
        "resolution_proposed": "orange",
        "pending_approval": "violet",
        "approved": "green",
        "rejected": "red",
        "resolved": "green",
        "closed": "gray",
    }
    return colors.get(status.lower(), "gray")


def render_ticket_detail(ticket, audit_logs, on_approve) -> None:
    st.subheader(f"Ticket: {ticket.ticket_id}")

    col1, col2 = st.columns(2)
    with col1:
        st.write(f"**Title:** {ticket.title}")
        st.write(f"**Description:** {ticket.description}")
        st.write(f"**Status:** {ticket.status}")
        st.write(f"**Category:** {ticket.category or '—'}")
        st.write(f"**Priority:** {ticket.priority or '—'}")
    with col2:
        st.write(f"**Employee:** {ticket.employee_email or '—'}")
        st.write(f"**Created:** {ticket.created_at}")
        st.write(f"**Updated:** {ticket.updated_at}")
        if ticket.resolved_at:
            st.write(f"**Resolved:** {ticket.resolved_at}")

    if ticket.classification_reasoning:
        with st.expander("Classification Reasoning", expanded=False):
            st.write(ticket.classification_reasoning)

    if ticket.investigation_findings:
        with st.expander("Investigation Findings", expanded=False):
            st.write(ticket.investigation_findings)

    if ticket.resolution_steps:
        with st.expander("Proposed Resolution Steps", expanded=True):
            st.write(ticket.resolution_steps)

    if ticket.requires_approval and ticket.status == "pending_approval":
        st.warning("⚠️ This ticket requires IT approval before the resolution can be executed.")
        with st.form(f"approval_form_{ticket.ticket_id}"):
            approver = st.text_input("Your Name/ID", placeholder="IT approver name")
            reason = st.text_area("Reason (optional)", placeholder="Approval/rejection reason")
            col_a, col_b = st.columns(2)
            with col_a:
                if st.form_submit_button("Approve", type="primary"):
                    if approver.strip():
                        on_approve(ticket.ticket_id, "approve", approver.strip(), reason.strip() or None)
                    else:
                        st.error("Approver name is required")
            with col_b:
                if st.form_submit_button("Reject", type="secondary"):
                    if approver.strip():
                        on_approve(ticket.ticket_id, "reject", approver.strip(), reason.strip() or None)
                    else:
                        st.error("Approver name is required")

    if audit_logs:
        st.subheader("Audit Trail")
        for log in audit_logs:
            with st.container(border=True):
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.write(f"**{log.step.replace('_', ' ').title()}** — {log.action}")
                    if log.details:
                        st.caption(log.details)
                with col2:
                    st.caption(log.created_at.strftime("%Y-%m-%d %H:%M"))
