"""Ticket submission form component."""

import streamlit as st


def render_ticket_form(on_submit) -> None:
    with st.form("ticket_form", clear_on_submit=True):
        st.subheader("Submit IT Support Ticket")
        col1, col2 = st.columns(2)
        with col1:
            title = st.text_input("Title", placeholder="e.g., Cannot connect to VPN")
        with col2:
            email = st.text_input("Your Email (optional)", placeholder="employee@company.com")
        description = st.text_area(
            "Description",
            placeholder="Describe the issue in detail...",
            height=120,
        )
        submitted = st.form_submit_button("Submit Ticket", type="primary")
        if submitted:
            if not title.strip() or not description.strip():
                st.error("Title and description are required")
            else:
                on_submit(title.strip(), description.strip(), email.strip() or None)


def render_ticket_submitted(ticket) -> None:
    st.success(f"Ticket **{ticket.ticket_id}** created successfully!")
    with st.expander("View Ticket Details", expanded=True):
        st.write(f"**Title:** {ticket.title}")
        st.write(f"**Description:** {ticket.description}")
        st.write(f"**Status:** {ticket.status}")
        if ticket.category:
            st.write(f"**Category:** {ticket.category}")
        if ticket.priority:
            st.write(f"**Priority:** {ticket.priority}")
        st.write(f"**Created:** {ticket.created_at}")
