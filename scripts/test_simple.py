import os
import chromadb
from langchain_ollama import OllamaLLM
import requests

results = []

results.append("TEST 1: CHROMA DB")
db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uwindsor_db")
client = chromadb.PersistentClient(path=db_path)
try:
    collection = client.get_collection("uwindsor_docs")
    count = collection.count()
    results.append(f"DB count: {count}")
    if count > 0:
        results.append(f"Sample URL: {collection.peek(1)['metadatas'][0]['source_url']}")
except Exception as e:
    results.append(f"DB error: {e}")

results.append("\nTEST 2: OLLAMA API")
try:
    res = requests.get("http://localhost:11434/")
    results.append(f"Ollama HTTP Status: {res.status_code}")
except Exception as e:
    results.append(f"Ollama connection error: {e}")

try:
    results.append("Testing model generation...")
    llm = OllamaLLM(model="qwen2.5:7b")
    response = llm.invoke("Say 'Hello' in one word.")
    results.append(f"LLM Response: {response.strip()}")
except Exception as e:
    results.append(f"Model error: {e}")

with open("test_results.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(results))
