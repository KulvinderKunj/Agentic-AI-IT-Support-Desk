import time
from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer
from core.config import Config

class VectorDBClient:
    def __init__(self):
        print(f"🧠 Initializing Local Embedding Model: {Config.EMBEDDING_MODEL_NAME}...")
        self.embed_model = SentenceTransformer(Config.EMBEDDING_MODEL_NAME)
        
        self.pc = Pinecone(api_key=Config.PINECONE_API_KEY)
        self.index_name = Config.PINECONE_INDEX_NAME
        
        # Check/Create Index
        existing_indexes = [i.name for i in self.pc.list_indexes()]
        if self.index_name not in existing_indexes:
            print(f"⚙️ Creating Pinecone Index: {self.index_name}")
            self.pc.create_index(
                name=self.index_name,
                dimension=384, # all-MiniLM-L6-v2 dimension
                metric='cosine',
                spec=ServerlessSpec(cloud='aws', region='us-east-1')
            )
            time.sleep(10) # Wait for init

        self.index = self.pc.Index(self.index_name)

    def get_embedding(self, text):
        return self.embed_model.encode(text).tolist()

    def search_kb(self, query, top_k=2):
        query_vector = self.get_embedding(query)
        results = self.index.query(
            vector=query_vector,
            top_k=top_k,
            include_metadata=True
        )
        return results['matches']