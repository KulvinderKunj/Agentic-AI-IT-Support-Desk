import os
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from core.config import Config
from core.models import Base, Ticket, AuditLog, EscalationRequest

# Ensure data directory exists
os.makedirs(os.path.dirname(Config.DB_PATH), exist_ok=True)

engine = create_engine(Config.DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Creates the tables if they don't exist."""
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- TICKET OPERATIONS ---

def create_ticket(ticket_ref, user_name, user_email, issue, category, priority):
    db = SessionLocal()
    new_ticket = Ticket(
        ticket_ref=ticket_ref,
        user_name=user_name,
        user_email=user_email,
        raw_issue=issue,
        category=category,
        priority=priority,
        status="Open"
    )
    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)
    db.close()
    return new_ticket

def update_ticket_status(ticket_id, status, resolution):
    db = SessionLocal()
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket:
        ticket.status = status
        ticket.resolution_summary = resolution
        db.commit()
    db.close()

# --- AUDIT & HISTORY OPERATIONS ---

def log_audit(ticket_db_id, ticket_ref, agent_name, action):
    """Saves every interaction (AI or Human) to the audit trail."""
    db = SessionLocal()
    log = AuditLog(
        ticket_id=ticket_db_id,
        ticket_ref=ticket_ref,
        agent_name=agent_name,
        action_taken=action
    )
    db.add(log)
    db.commit()
    db.close()

def get_chat_history(ticket_ref):
    """Fetches all previous messages for a ticket to show the Admin context."""
    db = SessionLocal()
    logs = db.query(AuditLog).filter(AuditLog.ticket_ref == ticket_ref).order_by(AuditLog.timestamp.asc()).all()
    db.close()
    return logs

# --- ESCALATION & HANDOFF OPERATIONS ---

def trigger_live_escalation(ticket_ref):
    db = SessionLocal()
    # Logic change: Check for ANY active request (Pending or Accepted)
    existing = db.query(EscalationRequest).filter(
        EscalationRequest.ticket_ref == ticket_ref, 
        EscalationRequest.status.in_(["Pending", "Accepted"])
    ).first()
    
    if not existing:
        req = EscalationRequest(ticket_ref=ticket_ref, status="Pending")
        db.add(req)
        db.commit()
    db.close()

def check_escalation_status(ticket_ref):
    """Used by the User UI to check if an admin has accepted the chat."""
    db = SessionLocal()
    req = db.query(EscalationRequest).filter(EscalationRequest.ticket_ref == ticket_ref).order_by(EscalationRequest.id.desc()).first()
    db.close()
    return req

def cleanup_expired_requests():
    """
    Finds pending requests older than 5 minutes and marks them as Timeout.
    This informs the User UI that no admin is available.
    """
    db = SessionLocal()
    # Define the 5-minute threshold
    threshold = datetime.utcnow() - timedelta(minutes=5)
    
    expired_reqs = db.query(EscalationRequest).filter(
        EscalationRequest.status == "Pending",
        EscalationRequest.created_at < threshold
    ).all()
    
    for req in expired_reqs:
        req.status = "Timeout"
        # Also update the main ticket status
        ticket = db.query(Ticket).filter(Ticket.ticket_ref == req.ticket_ref).first()
        if ticket:
            ticket.status = "Offline (Email Follow-up)"
            
    db.commit()
    db.close()