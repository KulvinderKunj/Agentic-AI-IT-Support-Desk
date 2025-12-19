import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    
    # Vector DB (Pinecone)
    PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
    PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")
    
    # LLM Configuration (Groq)
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    
    # If "openai/gpt-oss-20b" becomes available, just swap this string.
    MODEL_NAME = os.getenv("LLM_MODEL_NAME")

    # Embedding Configuration (Local - Free)
    # This runs on your machine, no API key needed.
    EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME")


    # Database
    # Ensures the DB is created in the assets/data folder
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DB_PATH = os.path.join(BASE_DIR, "assets", "data", "tickets.db")
    DATABASE_URL = f"sqlite:///{DB_PATH}"