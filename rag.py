"""
RAG pipeline for Nexus Learn.
Handles: chunking → embedding → ChromaDB storage → retrieval.
Called on PDF upload (index) and at query time (retrieve).
"""

import os
import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from llm import embed

CHROMA_DIR = os.getenv("CHROMA_DIR", "./chroma_store")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 500))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 50))
TOP_K = int(os.getenv("TOP_K", 5))

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=CHROMA_DIR)
    return _client


def _collection(lecture_id: str):
    """Get or create a ChromaDB collection for a specific lecture."""
    return _get_client().get_or_create_collection(
        name=f"lecture_{lecture_id}",
        metadata={"hnsw:space": "cosine"}
    )


def index_document(lecture_id: str, text: str = None, pages: list[dict] = None):
    """
    Chunk and embed a document, storing vectors in ChromaDB.
    Called when a trainer uploads a material.

    Args:
        lecture_id: Unique identifier for the lecture (DB id as string).
        text: Full extracted text (used for non-PDF formats).
        pages: List of {"text": str, "page": int} dicts (used for PDFs).
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    chunks = []
    metadatas = []

    if pages:
        # PDF: chunk per page, tag each chunk with its source page
        for page in pages:
            page_chunks = splitter.split_text(page["text"])
            for chunk in page_chunks:
                chunks.append(chunk)
                metadatas.append({"page": page["page"], "source_type": "pdf"})
    else:
        # Non-PDF: chunk the full text, tag with chunk index only
        raw_chunks = splitter.split_text(text or "")
        for i, chunk in enumerate(raw_chunks):
            chunks.append(chunk)
            metadatas.append({"chunk_index": i, "source_type": "text"})

    if not chunks:
        return

    collection = _collection(lecture_id)
    existing = collection.get()
    if existing["ids"]:
        collection.delete(ids=existing["ids"])

    embeddings = [embed(chunk) for chunk in chunks]
    ids = [f"{lecture_id}_chunk_{i}" for i in range(len(chunks))]

    collection.add(documents=chunks, embeddings=embeddings, ids=ids, metadatas=metadatas)


def retrieve(lecture_id: str, query: str, top_k: int = TOP_K) -> list[dict]:
    """
    Retrieve the most relevant chunks for a query from a lecture's collection.

    Args:
        lecture_id: The lecture to search within.
        query: The user query or generation prompt.
        top_k: Number of chunks to retrieve.

    Returns:
        List of dicts with 'text' and 'chunk_id' keys.
    """
    collection = _collection(lecture_id)
    if collection.count() == 0:
        return []

    query_embedding = embed(query)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count())
    )
    if not results["documents"]:
        return []
    return [
        {"text": doc, "chunk_id": cid, "metadata": meta}
        for doc, cid, meta in zip(
            results["documents"][0],
            results["ids"][0],
            results["metadatas"][0]
        )
    ]


def delete_document(lecture_id: str):
    """
    Remove a lecture's ChromaDB collection when the PDF is deleted.

    Args:
        lecture_id: The lecture whose vectors should be removed.
    """
    try:
        _get_client().delete_collection(f"lecture_{lecture_id}")
    except Exception:
        pass


def build_context(chunks: list[dict]) -> str:
    """Join retrieved chunks into a single context string for the prompt."""
    return "\n\n---\n\n".join(c["text"] for c in chunks)
