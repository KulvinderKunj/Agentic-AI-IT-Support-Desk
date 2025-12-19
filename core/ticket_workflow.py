from agents.intake_agent import IntakeAgent
from agents.knowledge_agent import KnowledgeAgent
from agents.resolution_agent import ResolutionAgent
from agents.escalation_agent import EscalationAgent
from core.db import create_ticket, log_audit, update_ticket_status

class TicketWorkflow:
    def __init__(self):
        self.intake = IntakeAgent()
        self.knowledge = KnowledgeAgent()
        self.resolution = ResolutionAgent()
        self.escalation = EscalationAgent()

    def run(self, ticket_ref, user_name, user_email, raw_input):
        log = []
        # 1. Intake
        intake = self.intake.process_request(user_name, user_email, raw_input)
        if not intake['valid_email']:
            return {"error": "Invalid Email Address."}
        
        priority = "High" if intake['is_urgent'] else "Medium"
        ticket_obj = create_ticket(ticket_ref, user_name, user_email, intake['summary'], intake['category'], priority)
        log_audit(ticket_obj.id, ticket_ref, "Intake Agent", f"Initial Classification: {intake['category']}")
        
        # 2. Knowledge & Resolution (First Pass)
        kb_res = self.knowledge.retrieve_solution(intake['category'], intake['summary'])
        
        if not kb_res['found']:
            esc_res = self.escalation.escalate(ticket_ref, raw_input, "No solution in KB")
            return {"status": "Escalated", "solution": esc_res['message'], "history": [f"🚨 Escalated: {intake['category']}"]}

        res_res = self.resolution.execute_resolution(intake['category'], kb_res['solution'])
        return {
            "ticket_db_id": ticket_obj.id,
            "ticket_ref": ticket_ref,
            "category": intake['category'],
            "status": res_res['status'],
            "solution": res_res['message'],
            "history": [f"✅ Intake: {intake['category']}", f"📘 KB Found: {kb_res['sop_title']}"]
        }

    def handle_follow_up(self, ticket_db_id, ticket_ref, category, user_feedback):
        """
        Processes a user's follow-up message when the first fix fails.
        """
        log_audit(ticket_db_id, ticket_ref, "User", f"Follow-up: {user_feedback}")
        
        # Ask Knowledge Agent for an alternative or deeper explanation
        # We pass the category and the feedback as the new search query
        kb_res = self.knowledge.retrieve_solution(category, user_feedback)
        
        if not kb_res['found']:
            esc_res = self.escalation.escalate(ticket_ref, user_feedback, "Follow-up failed to find new solution")
            update_ticket_status(ticket_db_id, "Escalated", "Failed after follow-up")
            return {"status": "Escalated", "solution": esc_res['message']}
        
        log_audit(ticket_db_id, ticket_ref, "Knowledge Agent", "Provided alternative troubleshooting")
        return {"status": "Open", "solution": kb_res['solution']}