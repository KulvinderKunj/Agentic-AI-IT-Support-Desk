from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from core.pinecone_client import VectorDBClient
from core.config import Config

class KnowledgeAgent:
    def __init__(self):
        self.llm = ChatGroq(
            groq_api_key=Config.GROQ_API_KEY,
            model_name=Config.MODEL_NAME,
            temperature=0.2
        )
        self.vector_db = VectorDBClient()

    def retrieve_solution(self, category, issue_summary):
        print(f"🔎 Knowledge Agent searching for: {issue_summary}")
        matches = self.vector_db.search_kb(issue_summary, top_k=1)
        
        if not matches or matches[0]['score'] < 0.35:
            return {"found": False, "solution": "No matching SOP found."}

        best_match = matches[0]
        sop = best_match['metadata']

        # Use {variables} without pre-formatting them with f-strings
        system_prompt = """
        You are an IT Support Agent. Use this SOP to solve the user's issue.
        
        SOP Title: {title}
        SOP Problem: {problem}
        Resolution Steps: {resolution}
        Do Not: {do_not}
        
        Output a friendly, step-by-step response for the user. Do not invent steps.
        """
        
        user_prompt = "Issue: {issue}"

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt), 
            ("user", user_prompt)
        ])
        
        chain = prompt | self.llm
        
        # Pass all variables in the invoke dictionary
        response = chain.invoke({
            "title": sop.get('title'),
            "problem": sop.get('problem'),
            "resolution": sop.get('resolution'),
            "do_not": sop.get('do_not'),
            "issue": issue_summary
        })
        
        return {
            "found": True,
            "sop_title": sop.get('title'),
            "solution": response.content,
            "metadata": sop
        }