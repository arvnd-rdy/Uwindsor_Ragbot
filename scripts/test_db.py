import os
import chromadb

def check_db():
    print("--- TEST 1: CHROMA DB ---")
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uwindsor_db")
    try:
        client = chromadb.PersistentClient(path=db_path)
        collection = client.get_collection("uwindsor_docs")
        count = collection.count()
        print(f"✅ SUCCESS: Database loaded from {db_path}")
        print(f"✅ Data found: {count} document chunks are vectorized and stored.")
        if count > 0:
            doc = collection.peek(1)
            print(f"Sample source URL: {doc['metadatas'][0]['source_url']}")
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == '__main__':
    check_db()
