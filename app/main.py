import sys
import os
import uuid
import time

# 1. FIX SYSTEM PATH: Add project root to path so we can import 'core' and 'agents'
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
from core.ticket_workflow import TicketWorkflow
from core.db import (
    init_db, 
    update_ticket_status, 
    trigger_live_escalation, 
    check_escalation_status,
    get_chat_history,
    log_audit
)

# Initialize Database on startup
init_db()

# --- PAGE CONFIG ---
st.set_page_config(page_title="AI IT Support Desk", page_icon="🤖", layout="wide")

# Custom CSS for a professional chat look
st.markdown("""
<style>
    .stChatMessage { border-radius: 15px; margin-bottom: 10px; }
    .stChatInputContainer { padding-bottom: 20px; }
</style>
""", unsafe_allow_html=True)

# --- SESSION STATE INITIALIZATION ---
if 'chat_history' not in st.session_state:
    st.session_state['chat_history'] = []
if 'ticket_active' not in st.session_state:
    st.session_state['ticket_active'] = False
if 'turn_count' not in st.session_state:
    st.session_state['turn_count'] = 0
if 'result' not in st.session_state:
    st.session_state['result'] = None
if 'admin_name' not in st.session_state:
    st.session_state['admin_name'] = None

# --- SIDEBAR: TICKET STATUS & ACTIONS ---
with st.sidebar:
    st.title("🛡️ System Control")
    if st.session_state['ticket_active']:
        res = st.session_state['result']
        st.success(f"**Ticket ID:** {res['ticket_ref']}")
        
        # --- DYNAMIC VISUAL TURN COUNTER (Updated to 3) ---
        if st.session_state['result']['status'] == "Open":
            current_turns = st.session_state['turn_count']
            max_turns = 3  # Changed from 5 to 3
            attempts_left = max_turns - current_turns
            
            st.markdown("### 🤖 AI Troubleshooting")
            st.write(f"**Attempt:** {current_turns} / {max_turns}")
            
            # Progress bar color logic for 3 turns
            if current_turns >= 3:
                bar_color = "red"
            elif current_turns == 2:
                bar_color = "orange"
            else:
                bar_color = "green"
                
            st.progress(current_turns / max_turns)
            st.caption(f"The AI will try {attempts_left} more times before calling an admin.")
        
        st.info(f"**Status:** {res['status']}")
        
        st.markdown("---")
        if st.button("✅ Mark as Resolved"):
            update_ticket_status(res['ticket_db_id'], "Resolved", "User confirmed resolution via UI.")
            st.session_state['ticket_active'] = False
            st.session_state['chat_history'] = []
            st.session_state['turn_count'] = 0
            st.rerun()
            
    else:
        st.write("No active ticket found.")

st.title("🤖 AI-Driven IT Support Desk")

# --- INITIAL INTAKE FORM ---
if not st.session_state['ticket_active']:
    with st.container(border=True):
        st.subheader("Submit a New Support Ticket")
        with st.form("intake_form"):
            col1, col2 = st.columns(2)
            with col1:
                u_name = st.text_input("Full Name", placeholder="John Doe")
            with col2:
                u_email = st.text_input("Work Email", placeholder="john@company.com")
            
            u_issue = st.text_area("What is the problem?", placeholder="e.g. My laptop is stuck...")
            submit_btn = st.form_submit_button("🚀 Launch troubleshooting")
            
            if submit_btn and u_name and u_email and u_issue:
                ticket_ref = f"TKT-{uuid.uuid4().hex[:6].upper()}"
                with st.spinner("🔄 Intake Agent analyzing issue..."):
                    wf = TicketWorkflow()
                    result = wf.run(ticket_ref, u_name, u_email, u_issue)
                    if "error" in result:
                        st.error(result["error"])
                    else:
                        st.session_state['result'] = result
                        st.session_state['ticket_active'] = True
                        st.session_state['chat_history'].append({"role": "user", "content": u_issue})
                        st.session_state['chat_history'].append({"role": "assistant", "content": result['solution']})
                        st.rerun()

# --- CONVERSATION INTERFACE ---
else:
    # 1. SYNC WITH DATABASE (Crucial for Human Chat)
    if st.session_state['result']['status'] == "Human_Active":
        history = get_chat_history(st.session_state['result']['ticket_ref'])
        st.session_state['chat_history'] = []
        for log in history:
            role = "user" if log.agent_name == "User" else "assistant"
            st.session_state['chat_history'].append({"role": role, "content": log.action_taken})

    # Display Chat History
    for message in st.session_state['chat_history']:
        if message["role"] == "assistant":
            icon = "👤" if st.session_state['result']['status'] == "Human_Active" else "🤖"
        else:
            icon = "🧑‍💻"
        with st.chat_message(message["role"], avatar=icon):
            st.markdown(message["content"])

    # 2. MONITOR STATUS
    current_status = st.session_state['result']['status']
    
    # --- CASE: ESCALATED (WAITING ROOM) ---
    if current_status == "Escalated":
        trigger_live_escalation(st.session_state['result']['ticket_ref'])
        
        status_container = st.empty()
        with status_container.container():
            st.warning("Connecting you to a Live Admin. Please wait...")
            with st.spinner("Searching for an available technician..."):
                check = check_escalation_status(st.session_state['result']['ticket_ref'])
                
                if check and check.status == "Accepted":
                    st.session_state['result']['status'] = "Human_Active"
                    st.session_state['admin_name'] = check.admin_name
                    status_container.empty()
                    st.rerun()
                elif check and check.status == "Timeout":
                    st.error("No human admins are available. We will contact you via email.")
                    if st.button("Start New Ticket"):
                        st.session_state['ticket_active'] = False
                        st.rerun()
                else:
                    time.sleep(2)
                    st.rerun()

    # --- CASE: RESOLVED ---
    elif current_status == "Resolved":
        st.balloons()
        st.success("Ticket Resolved! Thank you.")
        if st.button("Create Another Ticket"):
            st.session_state['ticket_active'] = False
            st.session_state['turn_count'] = 0
            st.rerun()
            
    # --- CASE: OPEN or HUMAN ACTIVE ---
    else:
        if current_status == "Human_Active":
            st.info(f"Connected to {st.session_state['admin_name']}. You can chat below.")
            
        if prompt := st.chat_input("Reply here..."):
            log_audit(st.session_state['result']['ticket_db_id'], 
                    st.session_state['result']['ticket_ref'], "User", prompt)
            
            if current_status == "Human_Active":
                st.rerun()
            else:
                # --- FORCED TURN LIMIT (Updated to 3 TRIES) ---
                st.session_state['turn_count'] += 1
                
                if st.session_state['turn_count'] >= 3:
                    st.session_state['result']['status'] = "Escalated"
                    st.rerun()
                else:
                    with st.chat_message("assistant", avatar="🤖"):
                        with st.spinner("🤖 AI evaluating follow-up..."):
                            wf = TicketWorkflow()
                            follow_up_res = wf.handle_follow_up(
                                st.session_state['result']['ticket_db_id'],
                                st.session_state['result']['ticket_ref'],
                                st.session_state['result']['category'],
                                prompt
                            )
                            st.session_state['chat_history'].append({"role": "assistant", "content": follow_up_res['solution']})
                            # Keep status Open until 3 turns pass
                            st.session_state['result']['status'] = "Open"
                            st.rerun()
        
        # Auto-refresh human chat to see admin replies
        if current_status == "Human_Active":
            time.sleep(2)
            st.rerun()