import json
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from core.config import Config

class IntakeAgent:
    def __init__(self):
        self.llm = ChatGroq(
            groq_api_key=Config.GROQ_API_KEY,
            model_name=Config.MODEL_NAME,
            temperature=0.0
        )

    def process_request(self, user_name, user_email, raw_input):
        # We use a raw string for the system prompt and let LangChain handle the variables
        system_prompt = """
        You are an IT Support Intake Agent.
        1. Validate Email: Check if the provided email is a valid format.
        2. Category: [Hardware, Software, Access, Network, Security, General].
        3. Urgency: True if user implies blocking issue/panic.
        4. Summary: 1-sentence title.
        
        Output JSON only:
        {{
            "valid_email": bool,
            "category": "string",
            "is_urgent": bool,
            "summary": "string"
        }}
        """
        
        user_prompt = "User: {u_name} ({u_email})\nInput: {u_input}"
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt), 
                ("user", user_prompt)
            ])
            chain = prompt | self.llm
            
            # Pass the variables explicitly here
            response = chain.invoke({
                "u_name": user_name,
                "u_email": user_email,
                "u_input": raw_input
            })
            
            content = response.content.replace("```json", "").replace("```", "").strip()
            return json.loads(content)
        except Exception as e:
            return {"valid_email": True, "category": "General", "is_urgent": False, "summary": f"Error: {str(e)}"}