import json
import os
import sys
import uuid
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from core.pinecone_client import VectorDBClient

def run():
    client = VectorDBClient()
    
    # Path to your master_kb.json
    path = os.path.join(os.path.dirname(__file__), r'../assets/kb/master_kb.json')
    if not os.path.exists(path):
        print(f"❌ File not found: {path}")
        return

    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        articles = data.get('kb_articles', [])

    vectors = []
    print(f"🚀 Ingesting {len(articles)} articles...")
    
    for i, art in enumerate(articles):
        meta = art.get('metadata', {})
        content = art.get('content', {})
        
        # Embed searchable text
        text = f"Title: {meta.get('title')} Problem: {content.get('problem')} Symptoms: {content.get('symptoms')}"
        vector = client.get_embedding(text)
        
        # Payload for retrieval
        payload = {
            "title": meta.get('title'),
            "problem": content.get('problem'),
            "resolution": "\n".join(content.get('resolution_steps', [])),
            "do_not": "\n".join(content.get('policy_guards', {}).get('do_not', []))
        }
        
        vectors.append((f"doc_{i}", vector, payload))
        
        if len(vectors) >= 50:
            client.index.upsert(vectors)
            vectors = []
            print(f"✅ Batch {i} uploaded.")

    if vectors:
        client.index.upsert(vectors)
        print("✅ Final batch uploaded.")

if __name__ == "__main__":
    run()