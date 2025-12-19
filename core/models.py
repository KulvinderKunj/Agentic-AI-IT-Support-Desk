from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True, index=True)
    ticket_ref = Column(String(50), unique=True, index=True)  # TKT-XXXXXX
    user_name = Column(String(100))
    user_email = Column(String(100))
    raw_issue = Column(Text)
    category = Column(String(50))
    priority = Column(String(20))
    status = Column(String(20), default="Open")  # Open, Resolved, Escalated
    resolution_summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True)
    ticket_id = Column(Integer, ForeignKey("tickets.id"))
    ticket_ref = Column(String(50)) # Redundant but useful for quick queries
    agent_name = Column(String(50))
    action_taken = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
class EscalationRequest(Base):
    __tablename__ = "escalation_requests"
    id = Column(Integer, primary_key=True)
    ticket_ref = Column(String(50), ForeignKey("tickets.ticket_ref"))
    status = Column(String(20), default="Pending") # Pending, Accepted, Timeout
    admin_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)