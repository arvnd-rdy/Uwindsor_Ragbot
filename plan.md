# UWindsor RAG Bot — Master Plan

> **Purpose:** This document is our living memory. Every micro-step is listed here.  
> After completing each step, we mark it ✅ with the date and any notes.  
> This ensures we never lose track of progress, even across sessions.

---

## Phase 1: Project Setup ✅ COMPLETED (2026-03-03)

- [x] Create folder structure (`data/raw_text/`, `scripts/`, `app/`, `uwindsor_db/`)
- [x] Initialize Git repository
- [x] Create `.gitignore` (ignoring `venv/`, `.env`, `uwindsor_db/`, `__pycache__/`)
- [x] Create `.env` template with `OPENAI_API_KEY` placeholder
- [x] Create Python virtual environment (`venv`)
- [x] Install core dependencies (`requests`, `beautifulsoup4`, `crawl4ai`, `langchain`, etc.)
- [x] Freeze dependencies to `requirements.txt`

### Tech Stack Decision (2026-03-03)
> **Decision:** Going fully open source and free. No paid APIs.

| Component     | Tool                              | Status     |
|---------------|-----------------------------------|------------|
| LLM           | Qwen 2.5 7B (via Ollama)         | ✅ Working |
| Embeddings    | HuggingFace `all-MiniLM-L6-v2`   | ✅ Working |
| Vector DB     | ChromaDB (local)                  | ✅ Installed |
| Scraping      | Crawl4AI                          | ✅ Installed |
| Orchestration | LangChain                         | ✅ Installed |
| Backend       | FastAPI                           | ✅ Installed |
| Frontend      | Streamlit                         | ✅ Installed |

- [x] Install Ollama on system
- [x] Pull `qwen2.5:7b` model (4.7 GB)
- [x] Install `sentence-transformers`, `langchain-ollama`, `langchain-huggingface`
- [x] Test: Qwen 2.5 responds to prompts — **PASSED**
- [x] Test: HuggingFace embeddings generate vectors — **PASSED**
- [x] Update `requirements.txt` with new packages

---

## Phase 2: Micro-Prototype (Prove the Pipeline)

> **Strategy:** Scrape 2-3 real UWindsor pages, chunk, vectorize, and ask a question.  
> If the bot answers correctly with a source link, the pipeline is proven.

### Step 2.1 — Pick Test Pages ✅
- [x] Identified 3 UWindsor pages: Important Dates, Residence, Admissions
- [x] Saved URLs to `data/test_urls.txt`

### Step 2.2 — Scrape Test Pages to Markdown (Partial ✅)
- [x] Wrote `scripts/scrape_test.py` using Crawl4AI (with content cleaning)
- [x] Scraped Important Dates page → `registrar_important_dates.md` (9.6KB, clean)
- [ ] Residence & Admissions pages timed out (JS-heavy, will retry later at scale)
- [x] **Test:** Inspected `.md` file — headers + upcoming events are clean and factual
- **Note:** 1 page is enough to prove the pipeline. Moving forward.

### Step 2.3 — Chunk and Vectorize ✅
- [x] Write `scripts/ingest_test.py`
- [x] Load `.md` files
- [x] Split using `MarkdownHeaderTextSplitter` (~500-1000 chars per chunk)
- [x] Attach metadata `{"source_url": "..."}` to every chunk
- [x] Embed using HuggingFace `all-MiniLM-L6-v2`
- [x] Store vectors in ChromaDB (`uwindsor_db/`)
- [x] **Test:** Print number of chunks stored, verify metadata is attached

### Step 2.4 — Query Test (The Moment of Truth) ✅
- [x] Write `scripts/query_test.py`
- [x] Accept a question as input
- [x] Convert question to vector
- [x] Search ChromaDB for top 3 relevant chunks
- [x] Send chunks + question to Qwen 2.5 via Ollama with strict system prompt
- [x] Print the answer + source URLs
- [x] **Test:** Ask "What is the drop deadline?" — does it answer with a source?

---

## Phase 3: Scaling the Data (Full UWindsor Brain) ✅

### Step 3.1 — Sitemap Filter ✅
- [x] Write `scripts/1_filter_sitemap.py`
- [x] Download `https://www.uwindsor.ca/sitemap.xml`
- [x] Filter out `/node/`, `/tags/`, pre-2024 dates
- [x] Output clean list to `data/gold_urls.txt`

### Step 3.2 — Mass Scrape ✅
- [x] Write `scripts/2_scrape_to_markdown.py`
- [x] Iterate over `gold_urls.txt` using `Crawl4AI`
- [x] Clean UWindsor headers/footers
- [x] Save individual `.md` files in `data/raw_text/`
- [x] Keep progress tracker so we can pause/resume

### Step 3.3 — Mass Ingest ✅
- [x] Write `scripts/3_ingest_vectors.py`
- [x] Load all `.md` files from `data/raw_text/`
- [x] Chunk, attach metadata, embed, store to ChromaDB
- [x] **Test:** Print total vectors stored, verify random metadata

---

## Phase 4: Backend (FastAPI) ✅

- [x] Write `app/backend.py`
- [x] Load ChromaDB on startup
- [x] Create `POST /ask` endpoint (accepts `{"question": "..."}`)
- [x] Retrieval: top 3-5 chunks from ChromaDB
- [x] Generation: send to Qwen 2.5 with strict system prompt
- [x] Return `{"answer": "...", "sources": ["url1", "url2"]}`
- [x] **Test:** Run with `uvicorn`, hit endpoint with `curl` or browser

---

## Phase 5: Frontend (Streamlit) ✅

- [x] Write `app/frontend.py`
- [x] Text input box for user question
- [x] Send question to FastAPI backend via POST
- [x] Display AI answer in chat bubble
- [x] Render source URLs as clickable links
- [x] **Test:** Run with `streamlit run`, ask a question, verify answer + links

---

## Phase 6: Testing & Tuning

- [ ] Test with 10+ diverse questions (facts, processes, tricky ones)
- [ ] Diagnose hallucinations → tighten system prompt
- [ ] Diagnose "I don't know" → check if page was scraped, adjust chunk size
- [ ] Diagnose stale answers → remove old data, re-vectorize

---

## Phase 7: Deployment & Maintenance

- [ ] Push to GitHub
- [ ] Deploy FastAPI backend (Render / Heroku)
- [ ] Deploy Streamlit frontend (Streamlit Cloud)
- [ ] Write weekly updater script (diff sitemap, re-scrape changed pages)

---

## Change Log

| 2026-03-03 | Phase 1 completed. All setup done. Free stack chosen. |
| 2026-03-04 | Phase 2 (Micro-Prototype) completed! End-to-end RAG pipeline proven without API keys. |
