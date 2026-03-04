"""
Micro-Prototype: Ingest scraped Markdown into ChromaDB.
- Loads .md files from data/raw_text/
- Splits into chunks using MarkdownHeaderTextSplitter
- Attaches source_url metadata to every chunk
- Embeds with HuggingFace all-MiniLM-L6-v2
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
    for filename in os.listdir(RAW_TEXT_DIR):
        if not filename.endswith(".md"):
            continue
        filepath = os.path.join(RAW_TEXT_DIR, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        source_url = extract_source_url(content)
        # Remove the source_url comment line from the content
        content = re.sub(r"<!-- source_url: .+? -->\n*", "", content).strip()
        documents.append((content, source_url))
        print(f"  Loaded: {filename} ({len(content)} chars) -> {source_url}")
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
        chunk_overlap=100,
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
    """Store chunks in ChromaDB with embeddings."""
    print(f"\nInitializing HuggingFace embeddings (all-MiniLM-L6-v2)...")
    embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    print(f"Creating ChromaDB at: {DB_DIR}")
    client = chromadb.PersistentClient(path=DB_DIR)

    # Delete existing collection if it exists (fresh start for testing)
    try:
        client.delete_collection(COLLECTION_NAME)
        print(f"  Deleted existing collection '{COLLECTION_NAME}'")
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"description": "UWindsor RAG Bot documents"}
    )

    # Prepare data for insertion
    ids = []
    documents = []
    metadatas = []
    embeddings_list = []

    print(f"\nEmbedding {len(chunks)} chunks...")
    texts_to_embed = [chunk_text for chunk_text, _ in chunks]
    embeddings = embedding_model.embed_documents(texts_to_embed)

    for i, (chunk_text, metadata) in enumerate(chunks):
        ids.append(f"chunk_{i}")
        documents.append(chunk_text)
        metadatas.append(metadata)
        embeddings_list.append(embeddings[i])

    # Add to collection
    collection.add(
        ids=ids,
        documents=documents,
        metadatas=metadatas,
        embeddings=embeddings_list,
    )

    print(f"\n✅ Stored {len(chunks)} chunks in ChromaDB")
    return collection


def main():
    print("=" * 50)
    print("UWindsor RAG Bot - Ingestion Pipeline")
    print("=" * 50)

    # Step 1: Load files
    print("\n📂 Loading markdown files...")
    documents = load_markdown_files()
    print(f"   Total files loaded: {len(documents)}")

    if not documents:
        print("❌ No .md files found in data/raw_text/. Run scrape_test.py first.")
        return

    # Step 2: Chunk
    print("\n✂️  Chunking documents...")
    chunks = chunk_documents(documents)
    print(f"   Total chunks created: {len(chunks)}")

    # Show sample chunks
    print("\n📋 Sample chunks:")
    for i, (text, meta) in enumerate(chunks[:3]):
        print(f"\n   --- Chunk {i} ---")
        print(f"   Source: {meta['source_url']}")
        print(f"   Header: {meta['header_context']}")
        print(f"   Text preview: {text[:150]}...")

    # Step 3: Embed and Store
    print("\n💾 Embedding and storing in ChromaDB...")
    collection = store_in_chromadb(chunks)

    # Verify
    count = collection.count()
    print(f"\n🔍 Verification: ChromaDB collection has {count} documents")

    # Quick test query
    print("\n🧪 Quick test query: 'withdrawal deadline'")
    embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    query_embedding = embedding_model.embed_query("withdrawal deadline")
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3,
    )
    print("   Top 3 results:")
    for i, (doc, meta) in enumerate(zip(results["documents"][0], results["metadatas"][0])):
        print(f"\n   Result {i+1}:")
        print(f"   Source: {meta['source_url']}")
        print(f"   Text: {doc[:200]}...")

    print("\n" + "=" * 50)
    print("✅ Ingestion complete!")
    print("=" * 50)


if __name__ == "__main__":
    main()
