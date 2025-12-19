class EscalationAgent:
    def escalate(self, ticket_ref, user_issue, reason):
        return {
            "status": "Escalated",
            "message": f"🚨 **Escalated to Tier 2**\n\n**Ticket:** {ticket_ref}\n**Reason:** {reason}\n**Issue:** {user_issue}\n\nA human agent will contact you shortly."
        }