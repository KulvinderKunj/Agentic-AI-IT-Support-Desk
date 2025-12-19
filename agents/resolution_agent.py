import time

class ResolutionAgent:
    def execute_resolution(self, category, solution_text):
        response = {
            "action_taken": "Provided Manual Instructions",
            "status": "Pending User Action",
            "message": solution_text
        }
        
        # Simulation Logic
        if category == "Access & Identity" and "password" in solution_text.lower():
            time.sleep(1)
            response["action_taken"] = "Simulated Password Reset"
            response["status"] = "Resolved"
            response["message"] = f"✅ **Auto-Fix:** A password reset link has been sent to your email.\n\n{solution_text}"
            
        elif category == "Software" and "license" in solution_text.lower():
            time.sleep(1)
            response["action_taken"] = "Simulated License Provisioning"
            response["status"] = "Resolved"
            response["message"] = f"✅ **Auto-Fix:** License assigned. Please restart the app.\n\n{solution_text}"

        return response