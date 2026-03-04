# UWindsor RAG Bot 🎓

A fully open-source, local, and private Retrieval-Augmented Generation (RAG) chatbot designed specifically for the University of Windsor. 

## The Problem
University websites are massive. Finding specific information—like the exact drop deadline for a course, residence application dates, or faculty contact info—usually requires digging through a maze of links, PDFs, and search results. Generic AI models like ChatGPT often hallucinate dates or give outdated information because they don't have real-time access to the university's internal pages.

## The Solution
This project solves that problem by building a custom "second brain" for an AI. 

We scraped almost 200 of the most important pages from the UWindsor website, cleaned the data, and stored it in a local database. When you ask a question, the bot instantly reads the relevant pages and gives you an exact, cited answer. It doesn't guess—it only answers based on the real UWindsor website context.

## How It Works (The Tech Stack)
This project is built **100% free and open-source**. It does not use paid OpenAI APIs. Everything runs locally on your machine.

1. **Scraping (Crawl4AI):** An intelligent AI web scraper that reads the UWindsor sitemap, ignores junk pages, and extracts the core textual content from raw HTML into clean Markdown.
2. **Embedding (HuggingFace):** We use the `all-MiniLM-L6-v2` model to turn those text pages into mathematical vectors (embeddings) so the AI can understand the meaning of the text.
3. **Database (ChromaDB):** A local vector database that stores all 3,000+ chunks of UWindsor data, allowing for lightning-fast semantic search.
4. **LLM Engine (Ollama):** We use the powerful `Qwen 2.5 (7B)` large language model running locally on your hardware to read the context and generate human-like answers.
5. **Backend (FastAPI):** A robust Python API that connects the user's questions to the database and the LLM.
6. **Frontend (Streamlit):** A clean, modern chat interface for the user to interact with the bot.

---

## How to Run This on Your Computer

If you want to run your own UWindsor AI Advisor, follow these steps.

### Prerequisites
1. Install [Python 3.10+](https://www.python.org/downloads/)
2. Install [Ollama](https://ollama.com/)
3. Once Ollama is installed, open your terminal and download the Qwen model:
   ```bash
   ollama run qwen2.5:7b
   ```

### 1. Setup the Project
Clone this repository and set up the Python environment:

```bash
git clone https://github.com/arvnd-rdy/Uwindsor_Ragbot.git
cd Uwindsor_Ragbot

# Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\activate  # On Mac/Linux: source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Build the "Brain" (Scrape & Ingest)
*Note: This scrapes data directly from UWindsor and vectorizes it. It may take a few minutes.*

Make sure your virtual environment is activated, then run:

```bash
# 1. Get the list of clean URLs from the sitemap
python scripts/1_filter_sitemap.py

# 2. Scrape the content from the URLs
python scripts/2_scrape_to_markdown.py

# 3. Vectorize the content and build the ChromaDB
python scripts/3_ingest_vectors.py
```

### 3. Start the Chatbot
You need to start two terminal windows to run the app.

**Terminal 1 (The Backend server):**
```bash
.\venv\Scripts\activate
uvicorn app.backend:app --host 127.0.0.1 --port 8000
```
*Wait until it says "Application startup complete".*

**Terminal 2 (The Frontend UI):**
```bash
.\venv\Scripts\activate
streamlit run app/frontend.py
```

A browser window will automatically open with the chat interface. You can now ask questions like:
- *"When is the drop deadline for Winter?"*
- *"Where is the engineering building?"*
- *"How do I apply for residence?"*
