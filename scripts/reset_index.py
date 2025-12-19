from pinecone import Pinecone
import os
from dotenv import load_dotenv

# Load environment variables (API Keys)
load_dotenv()

# Initialize Pinecone
pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index_name = "it-support-kb"

# Delete the mismatched index
if index_name in [i.name for i in pc.list_indexes()]:
    print(f"🗑️ Deleting index '{index_name}' due to dimension mismatch...")
    pc.delete_index(index_name)
    print("✅ Index deleted successfully.")
else:
    print(f"ℹ️ Index '{index_name}' not found. Nothing to delete.")

print("🚀 Now you can run: python scripts/ingest_kb.py")