"""
Micro-Prototype: Query Tester
- Takes a user question
- Embeds the question using HuggingFace
- Retrieves top 3 chunks from ChromaDB
- Prompts Qwen 2.5 (Ollama) with context and question
- Prints the answer and source URLs
"""

import os
import chromadb
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import OllamaLLM

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "uwindsor_db")
COLLECTION_NAME = "uwindsor_docs"

def main():
    print("=" * 50)
    print("🎓 UWindsor RAG Bot - Test Query")
    print("=" * 50)

    # 1. Initialize DB and Embeddings
    print("\n[1] Loading ChromaDB and Embeddings...")
    embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    client = chromadb.PersistentClient(path=DB_DIR)
    
    try:
        collection = client.get_collection(name=COLLECTION_NAME)
        print(f"    ✓ Connected to '{COLLECTION_NAME}' (Total documents: {collection.count()})")
    except Exception as e:
        print(f"    ❌ Error: Collection not found. Run ingest_test.py first. ({e})")
        return

    # 2. Get User Question
    question = "What is the drop deadline for Winter 2026 courses?"
    print(f"\n[2] User Question: '{question}'")

    # 3. Retrieve Context
    print("\n[3] Retrieving closest chunks...")
    query_embedding = embedding_model.embed_query(question)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    
    if not documents:
        print("    ❌ No relevant chunks found in the database.")
        return

    # Combine retrieved text into a single context string
    context_parts = []
    source_urls = set()
    
    for i, (doc, meta) in enumerate(zip(documents, metadatas)):
        source_url = meta.get("source_url", "Unknown source")
        source_urls.add(source_url)
        context_parts.append(f"--- Chunk {i+1} (Source: {source_url}) ---\n{doc}")
        print(f"    ✓ Retrieved chunk {i+1} from {source_url}")

    context_text = "\n\n".join(context_parts)

    # 4. Prompt LLM
    print("\n[4] Generating answer with Qwen 2.5 (Ollama)...")
    llm = OllamaLLM(model="qwen2.5:7b")
    
    system_prompt = f"""You are a helpful and precise academic advisor for the University of Windsor.
Answer the student's question ONLY using the provided context below.
If the answer is not contained in the context, say "I don't know based on the provided information."
Do NOT make up any information or use outside knowledge.

CONTEXT:
{context_text}

QUESTION:
{question}

ANSWER:"""

    response = llm.invoke(system_prompt)

    # 5. Output Result
    print("\n" + "=" * 50)
    print("🤖 AI RESPONSE:")
    print("-" * 50)
    print(response.strip())
    print("\n📚 SOURCES:")
    for url in source_urls:
        print(f"- {url}")
    print("=" * 50)


if __name__ == "__main__":
    main()
