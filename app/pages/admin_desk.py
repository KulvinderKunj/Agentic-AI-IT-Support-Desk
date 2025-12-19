import streamlit as st
import pandas as pd
import sys
import os
import time
from sqlalchemy import create_engine

# 1. FIX SYSTEM PATH: Go up two levels to find 'core'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from core.config import Config
from core.db import (
    SessionLocal, 
    cleanup_expired_requests, 
    get_chat_history, 
    update_ticket_status
)
from core.models import Ticket, AuditLog, EscalationRequest

# Page Config
st.set_page_config(page_title="Admin Control Center", layout="wide")

# Database Engine
engine = create_engine(Config.DATABASE_URL)

# --- AUTO-CLEANUP ---
# Automatically mark pending requests older than 5 minutes as 'Timeout'
cleanup_expired_requests()

st.title("🛡️ IT Admin Control Center")

# --- TABS FOR ORGANIZATION ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📥 Live Handoff Queue", 
    "✅ Resolved Queues", 
    "❌ Not Resolved Queues",
    "🎫 Global Ticket Management", 
    "📜 System Audit Logs"
])

# Use a shared DB session for the main rendering
db = SessionLocal()

# --- TAB 1: LIVE HANDOFF ---
with tab1:
    st.subheader("Incoming Escalation Requests")
    
    # 1. Show Pending Requests
    pending = db.query(EscalationRequest).filter(EscalationRequest.status == "Pending").all()
    if pending:
        for req in pending:
            with st.container(border=True):
                col1, col2, col3 = st.columns([2, 2, 1])
                col1.write(f"**Ticket:** `{req.ticket_ref}`")
                col2.write(f"**Requested At:** {req.created_at.strftime('%H:%M:%S')}")
                # Using unique ID in key to prevent duplicate element errors
                if col3.button("🤝 Accept Chat", key=f"acc_{req.ticket_ref}_{req.id}"):
                    req.status = "Accepted"
                    req.admin_name = "Admin_Alpha"
                    db.commit()
                    st.success(f"Connected to {req.ticket_ref}")
                    st.rerun()
    else:
        st.info("No pending escalation requests at the moment.")

    st.markdown("---")
    
    # 2. Show Accepted (Active) Chats with History
    st.subheader("💬 My Active Chats")
    active = db.query(EscalationRequest).filter(
        EscalationRequest.status == "Accepted", 
        EscalationRequest.admin_name == "Admin_Alpha"
    ).all()

    if active:
        for req in active:
            with st.expander(f"🔴 Live Chat: {req.ticket_ref}", expanded=True):
                # Fetch and display full conversation history
                history = get_chat_history(req.ticket_ref)
                for log in history:
                    if log.agent_name == "User":
                        with st.chat_message("user", avatar="🧑‍💻"):
                            st.write(f"**User:** {log.action_taken}")
                    else:
                        with st.chat_message("assistant", avatar="🤖"):
                            st.write(f"**{log.agent_name}:** {log.action_taken}")

                st.markdown("---")
                
                # Admin Response Box - Unique key using req.id
                admin_reply = st.text_area("Type your message...", key=f"input_{req.ticket_ref}_{req.id}")
                
                c1, c2, c3 = st.columns(3)
                
                if c1.button("📤 Send Message", key=f"send_{req.ticket_ref}_{req.id}"):
                    if admin_reply:
                        ticket = db.query(Ticket).filter(Ticket.ticket_ref == req.ticket_ref).first()
                        new_log = AuditLog(
                            ticket_id=ticket.id,
                            ticket_ref=req.ticket_ref,
                            agent_name="Admin_Alpha",
                            action_taken=admin_reply
                        )
                        db.add(new_log)
                        db.commit()
                        st.rerun()

                if c2.button("✅ Mark Resolved", key=f"resolve_{req.ticket_ref}_{req.id}"):
                    req.status = "Resolved"
                    ticket = db.query(Ticket).filter(Ticket.ticket_ref == req.ticket_ref).first()
                    update_ticket_status(ticket.id, "Resolved", "Resolved by Admin_Alpha via live chat.")
                    db.commit()
                    st.rerun()

                if c3.button("❌ Mark Unresolved", key=f"fail_{req.ticket_ref}_{req.id}"):
                    req.status = "Unresolved"
                    ticket = db.query(Ticket).filter(Ticket.ticket_ref == req.ticket_ref).first()
                    update_ticket_status(ticket.id, "Not Resolved", "Escalated but unresolved by Admin.")
                    db.commit()
                    st.rerun()
    else:
        st.caption("You have no active chats assigned.")

# --- TAB 2: RESOLVED QUEUES ---
with tab2:
    st.subheader("Completed Resolutions")
    df_res = pd.read_sql("SELECT * FROM tickets WHERE status='Resolved' ORDER BY created_at DESC", engine)
    st.dataframe(df_res, use_container_width=True)

# --- TAB 3: NOT RESOLVED QUEUES ---
with tab3:
    st.subheader("Tickets Needing Further Attention")
    df_unres = pd.read_sql("SELECT * FROM tickets WHERE status='Not Resolved' ORDER BY created_at DESC", engine)
    st.dataframe(df_unres, use_container_width=True)

# --- TAB 4: GLOBAL TICKET MANAGEMENT ---
with tab4:
    st.subheader("All Tickets Dashboard")
    df_tickets = pd.read_sql("SELECT * FROM tickets ORDER BY created_at DESC", engine)
    st.dataframe(df_tickets, use_container_width=True)

# --- TAB 5: AUDIT LOGS ---
with tab5:
    st.subheader("Full System Audit Trail")
    df_logs = pd.read_sql("SELECT * FROM audit_logs ORDER BY timestamp DESC", engine)
    st.dataframe(df_logs, use_container_width=True)

# --- AUTO-REFRESH LOGIC ---
# If there are active conversations, we refresh every 5 seconds to show user replies
if active:
    db.close()
    time.sleep(5)
    st.rerun()
else:
    db.close()