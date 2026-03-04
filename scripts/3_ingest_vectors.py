"""
Phase 3.3: Mass Vector Ingestion
- Loads all .md files from data/raw_text/
- Splits into chunks using MarkdownHeaderTextSplitter
- Attaches source_url metadata to every chunk
- Embeds with HuggingFace all-MiniLM-L6-v2 in batches
- Stores in local ChromaDB at uwindsor_db/
"""

import os
import re
import chromadb
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_TEXT_DIR = os.path.join(BASE_DIR, "data", "raw_text")
DB_DIR = os.path.join(BASE_DIR, "uwindsor_db")
COLLECTION_NAME = "uwindsor_docs"


def extract_source_url(content: str) -> str:
    """Extract source URL from the HTML comment at the top of the file."""
    match = re.search(r"<!-- source_url: (.+?) -->", content)
    return match.group(1) if match else "unknown"


def load_markdown_files():
    """Load all .md files and return list of (content, source_url) tuples."""
    documents = []
    files = [f for f in os.listdir(RAW_TEXT_DIR) if f.endswith(".md")]
    print(f"Loading {len(files)} markdown files from {RAW_TEXT_DIR}...")
    for filename in files:
        filepath = os.path.join(RAW_TEXT_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            source_url = extract_source_url(content)
            # Remove the source_url comment line from the content
            content = re.sub(r"<!-- source_url: .+? -->\n*", "", content).strip()
            if len(content) > 50:
                documents.append((content, source_url))
        except Exception as e:
            print(f"  Error reading {filename}: {e}")
    return documents


def chunk_documents(documents):
    """Split documents into semantic chunks."""
    # First split by markdown headers to preserve structure
    headers_to_split = [
        ("#", "Header1"),
        ("##", "Header2"),
        ("###", "Header3"),
    ]
    md_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split)

    # Then split large chunks further into smaller pieces
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    all_chunks = []
    for content, source_url in documents:
        # Split by headers first
        md_chunks = md_splitter.split_text(content)

        for chunk in md_chunks:
            # Build header context string
            header_parts = []
            if chunk.metadata.get("Header1"):
                header_parts.append(chunk.metadata["Header1"])
            if chunk.metadata.get("Header2"):
                header_parts.append(chunk.metadata["Header2"])
            if chunk.metadata.get("Header3"):
                header_parts.append(chunk.metadata["Header3"])
            header_context = " > ".join(header_parts)

            # Split further if chunk is too large
            sub_chunks = text_splitter.split_text(chunk.page_content)

            for sub_chunk in sub_chunks:
                # Prepend header context to the chunk text
                if header_context:
                    chunk_text = f"[{header_context}]\n{sub_chunk}"
                else:
                    chunk_text = sub_chunk

                metadata = {
                    "source_url": source_url,
                    "header_context": header_context,
                }

                all_chunks.append((chunk_text, metadata))

    return all_chunks


def store_in_chromadb(chunks):
    """Store chunks in ChromaDB with embeddings in batches."""
    print(f"\nInitializing HuggingFace embeddings (all-MiniLM-L6-v2)...")
    embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    print(f"Connecting to ChromaDB at: {DB_DIR}")
    client = chromadb.PersistentClient(path=DB_DIR)

    # Delete existing collection if it exists to replace with the mass ingested one
    try:
        client.delete_collection(COLLECTION_NAME)
        print(f"  Deleted existing collection '{COLLECTION_NAME}' to start fresh.")
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"description": "UWindsor RAG Bot documents"}
    )

    # Prepare data for insertion
    total_chunks = len(chunks)
    print(f"\nEmbedding and storing {total_chunks} chunks in batches...")
    
    batch_size = 500
    for i in range(0, total_chunks, batch_size):
        batch = chunks[i:i + batch_size]
        print(f"  Processing batch {i//batch_size + 1} (Chunks {i+1} to {min(i+batch_size, total_chunks)})...")
        
        texts_to_embed = [chunk_text for chunk_text, _ in batch]
        embeddings = embedding_model.embed_documents(texts_to_embed)
        
        ids = [f"chunk_{j}" for j in range(i, i + len(batch))]
        documents = texts_to_embed
        metadatas = [metadata for _, metadata in batch]
        
        collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )

    print(f"\n✅ Successfully stored {total_chunks} chunks in ChromaDB")
    return collection


def main():
    print("=" * 50)
    print("UWindsor RAG Bot - Mass Ingestion Pipeline")
    print("=" * 50)

    # Step 1: Load files
    print("\n📂 Loading markdown files...")
    documents = load_markdown_files()
    print(f"   Total valid files loaded: {len(documents)}")

    if not documents:
        print("❌ No .md files found in data/raw_text/. Run mass scraper first.")
        return

    # Step 2: Chunk
    print("\n✂️  Chunking documents...")
    chunks = chunk_documents(documents)
    print(f"   Total chunks created: {len(chunks)}")

    # Step 3: Embed and Store
    print("\n💾 Embedding and storing in ChromaDB...")
    collection = store_in_chromadb(chunks)

    # Verify
    count = collection.count()
    print(f"\n🔍 Verification: ChromaDB collection has {count} documents")

    print("\n" + "=" * 50)
    print("✅ Mass Ingestion complete! The Brain is ready.")
    print("=" * 50)


if __name__ == "__main__":
    main()
