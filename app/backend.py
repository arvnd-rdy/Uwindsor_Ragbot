import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import chromadb
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_ollama import OllamaLLM

# Paths (backend.py is in app/, so its parent is the project root)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "uwindsor_db")
COLLECTION_NAME = "uwindsor_docs"

print(f"DEBUG: BASE_DIR is {BASE_DIR}")
print(f"DEBUG: DB_DIR is {DB_DIR}")

# Global variables to hold models and DB connection
db_collection = None
embedding_model = None
llm = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI startup and shutdown."""
    global db_collection, embedding_model, llm
    
    print("🚀 Starting FastAPI Server...")
    print(f"Loading ChromaDB from: {DB_DIR}")
    
    try:
        # Initialize Embeddings
        embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        print("✅ Embeddings model loaded.")
        
        # Initialize DB
        client = chromadb.PersistentClient(path=DB_DIR)
        db_collection = client.get_collection(name=COLLECTION_NAME)
        print(f"✅ ChromaDB collection '{COLLECTION_NAME}' loaded with {db_collection.count()} documents.")
        
        # Initialize LLM
        llm = OllamaLLM(model="qwen2.5:7b")
        print("✅ Qwen 2.5 7B initialized via Ollama.")
        
    except Exception as e:
        print(f"❌ Error during startup: {str(e)}")
        print("Ensure 'uwindsor_db' exists. Run ingest_test.py first.")
        
    yield  # Server is running
    
    print("🛑 Shutting down server...")


app = FastAPI(
    title="UWindsor RAG Bot API",
    description="Backend API for the University of Windsor AI Chatbot",
    version="1.0.0",
    lifespan=lifespan
)


class ChatRequest(BaseModel):
    question: str

class ChatResponse(BaseModel):
    answer: str
    sources: list[str]


@app.get("/")
def read_root():
    return {"status": "RAG Bot Backend is running. Use POST /ask to chat."}


@app.post("/ask", response_model=ChatResponse)
def ask_question(request: ChatRequest):
    """
    Given a question, retrieves the most relevant chunks from ChromaDB,
    prompts the LLM, and returns the answer with source URLs.
    """
    if db_collection is None:
        raise HTTPException(status_code=500, detail="Database not initialized correctly.")
        
    try:
        # 1. Embed the question
        query_embedding = embedding_model.embed_query(request.question)
        
        # 2. Retrieve top 3 relevant chunks
        results = db_collection.query(
            query_embeddings=[query_embedding],
            n_results=3
        )
        
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        
        if not documents:
            return ChatResponse(
                answer="I could not find any information to answer that question.",
                sources=[]
            )
            
        # 3. Format the context
        context_parts = []
        source_urls = set()
        
        for doc, meta in zip(documents, metadatas):
            source_url = meta.get("source_url", "Unknown source")
            source_urls.add(source_url)
            context_parts.append(f"--- Information from {source_url} ---\n{doc}")
            
        context_text = "\n\n".join(context_parts)
        
        # 4. Prompt the LLM
        system_prompt = f"""You are a helpful academic advisor for the University of Windsor.
Your job is to answer the student's questions using ONLY the provided context.

RULES:
1. If the user is just saying hello or greeting you (e.g., "hi", "hey"), respond with a friendly greeting and ask how you can help them with UWindsor information.
2. For factual questions, you MUST answer ONLY using the context below. If the context contains words similar to the question (like 'withdraw' instead of 'drop'), use that information.
3. If the answer to a factual question is NOT in the context, say "I don't know based on the provided information." Do NOT make up any information, guess dates, or use outside knowledge.

CONTEXT:
{context_text}

QUESTION:
{request.question}

ANSWER:"""

        answer = llm.invoke(system_prompt)
        
        # 5. Return JSON response
        return ChatResponse(
            answer=answer.strip(),
            sources=list(source_urls)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
