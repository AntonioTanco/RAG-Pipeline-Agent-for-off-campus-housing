"""
generator.py – Embedding, vector storage, retrieval, and LLM generation.

Responsibilities
────────────────
1. Embed chunks (from ingest.py) with SentenceTransformer (all-MiniLM-L6-v2).
2. Persist embeddings + metadata in a local ChromaDB collection.
3. Retrieve the top-k most semantically relevant chunks for a free-text query.
4. Generate a grounded, cited answer via the Groq Chat API.

Environment variables
─────────────────────
  GROQ_API_KEY   – your Groq API key  (required for generation)

Tunable constants
─────────────────
  N_RESULTS      – number of chunks retrieved per query  (default: 10)
  GROQ_MODEL     – Groq model ID
  CHROMA_DIR     – directory where ChromaDB persists its files

Usage (standalone)
──────────────────
  # Ingest + embed once, then run a test query
  python generator.py

  # From another module
  from generator import embed_and_store, query_llm
  result = query_llm("What neighborhoods do students rent in?")
  print(result["answer"])
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import chromadb
from chromadb.config import Settings
from groq import Groq
from sentence_transformers import SentenceTransformer

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
COLLECTION_NAME: str = "fordham_housing"
CHROMA_DIR: str = "chroma_db"
N_RESULTS: int = 10           # top-k chunks per query (adjust per planning.md)
GROQ_MODEL: str = "llama-3.3-70b-versatile"

SYSTEM_PROMPT: str = """\
You are a knowledgeable and friendly assistant for Fordham University students \
seeking information about off-campus housing and university commuter resources \
at the Rose Hill campus.

Rules you must follow:
1. Answer using ONLY the numbered context chunks provided — do not fabricate \
   facts or draw on outside knowledge.
2. If the answer is not in the context, say so clearly and suggest the student \
   contact the Commuter Student Services office at Fordham.
3. Keep your answer concise and well-organised (short paragraphs preferred).
4. At the end of every response, include a "**Sources**" section that lists \
   the URL and section for each context chunk you actually used. \
   Format each line as:  • <heading> > <subheading> — <url>
5. Never repeat the same source twice in the Sources section.
"""

# ---------------------------------------------------------------------------
# Module-level singletons (lazy-loaded on first use)
# ---------------------------------------------------------------------------

_embedder: SentenceTransformer | None = None
_chroma_client: chromadb.PersistentClient | None = None
_collection: chromadb.Collection | None = None


# ---------------------------------------------------------------------------
# Singleton accessors
# ---------------------------------------------------------------------------


def _get_embedder() -> SentenceTransformer:
    """Return the SentenceTransformer model, loading it on first call."""
    global _embedder
    if _embedder is None:
        print(f"[generator] Loading embedding model: {EMBEDDING_MODEL} …")
        _embedder = SentenceTransformer(EMBEDDING_MODEL)
    return _embedder


def get_collection() -> chromadb.Collection:
    """
    Return (or create) the persistent ChromaDB collection.

    The collection uses cosine similarity so that scores are independent
    of embedding magnitude.
    """
    global _chroma_client, _collection
    if _collection is None:
        _chroma_client = chromadb.PersistentClient(
            path=CHROMA_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
        _collection = _chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


# ---------------------------------------------------------------------------
# Embedding & storage
# ---------------------------------------------------------------------------


def embed_and_store(chunks: list[dict[str, Any]]) -> None:
    """
    Embed *chunks* and upsert them into ChromaDB.

    Parameters
    ──────────
    chunks : list of dicts with keys ``text`` and ``metadata``.

    Behaviour
    ─────────
    • Deterministic IDs (UUID5) mean re-running is safe – existing docs are
      replaced in-place rather than duplicated.
    • Progress bar is shown during encoding for visibility.
    """
    if not chunks:
        print("[generator] No chunks to store.")
        return

    collection = get_collection()
    embedder = _get_embedder()

    texts: list[str] = [c["text"] for c in chunks]
    metadatas: list[dict] = [c["metadata"] for c in chunks]

    print(f"[generator] Encoding {len(texts)} chunks …")
    embeddings: list[list[float]] = embedder.encode(
        texts,
        show_progress_bar=True,
        batch_size=64,
    ).tolist()

    # Build deterministic IDs from file + heading + position index
    # so the same document re-ingested produces the same IDs (safe upsert).
    ids: list[str] = [
        str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{m['file_name']}::{m['heading']}::{i}",
            )
        )
        for i, m in enumerate(metadatas)
    ]

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=texts,
        metadatas=metadatas,
    )
    print(f"[generator] ✓ Stored {len(ids)} chunks in ChromaDB ({CHROMA_DIR}/).")


# ---------------------------------------------------------------------------
# Retrieval
# ---------------------------------------------------------------------------


def retrieve(query: str, n_results: int = N_RESULTS) -> list[dict[str, Any]]:
    """
    Embed *query* and return the *n_results* most semantically similar chunks.

    Returns
    ───────
    List of dicts with keys:
      ``text``      – the chunk's full text
      ``metadata``  – the chunk's metadata dict
      ``distance``  – cosine distance (lower = more similar)
    """
    collection = get_collection()
    if collection.count() == 0:
        raise RuntimeError(
            "ChromaDB collection is empty. "
            "Run embed_and_store() before calling retrieve()."
        )

    embedder = _get_embedder()
    query_embedding: list[float] = embedder.encode(query).tolist()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    retrieved: list[dict[str, Any]] = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        retrieved.append({"text": doc, "metadata": meta, "distance": dist})

    return retrieved


# ---------------------------------------------------------------------------
# Generation
# ---------------------------------------------------------------------------


def _build_context_block(chunks: list[dict[str, Any]]) -> str:
    """
    Render retrieved chunks as a numbered, labelled context block.

    Each entry carries its source URL and heading so the LLM can cite them.
    """
    sections: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        meta = chunk["metadata"]
        heading = meta.get("heading", "")
        subheading = meta.get("subheading", "")
        part = meta.get("part_number", "1")
        total = meta.get("total_parts", "1")

        location = f"{heading} > {subheading}" if subheading else heading
        part_label = f" (Part {part}/{total})" if total != "1" else ""

        header = (
            f"[{i}] Section: {location}{part_label} | "
            f"Source: {meta.get('url', 'unknown')}"
        )
        sections.append(f"{header}\n{chunk['text']}")
    return "\n\n---\n\n".join(sections)


def query_llm(
    user_query: str,
    n_results: int = N_RESULTS,
) -> dict[str, Any]:
    """
    Full RAG pipeline: retrieve → augment prompt → generate cited answer.

    Parameters
    ──────────
    user_query : the student's free-text question
    n_results  : how many chunks to retrieve (overrides module default)

    Returns
    ───────
    dict with keys:
      ``answer``   – LLM response string (includes Sources section)
      ``sources``  – list of metadata dicts for each retrieved chunk
      ``chunks``   – raw retrieved chunk dicts (useful for debugging)

    Raises
    ──────
    EnvironmentError  – if GROQ_API_KEY is not set
    RuntimeError      – if the ChromaDB collection is empty
    """
    # 1. Retrieve relevant chunks
    chunks = retrieve(user_query, n_results=n_results)

    if not chunks:
        return {
            "answer": (
                "I'm sorry, I couldn't find relevant information in the "
                "knowledge base for your question.\n\n"
                "Please contact the Fordham Commuter Student Services office "
                "directly for assistance:\n"
                "https://www.fordham.edu/student-life/commuter-student-services/"
                "rose-hill-commuter-student-services/information-and-services/"
            ),
            "sources": [],
            "chunks": [],
        }

    # 2. Build augmented prompt
    context_block = _build_context_block(chunks)
    user_message = (
        f"Context (use only this to answer):\n\n"
        f"{context_block}\n\n"
        f"---\n\n"
        f"Student question: {user_query}"
    )

    # 3. Call Groq
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY environment variable is not set. "
            "Export it before running the application."
        )

    client = Groq(api_key=api_key)
    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.2,      # low temperature → factual, grounded answers
        max_tokens=1024,
    )

    answer: str = completion.choices[0].message.content.strip()
    sources: list[dict] = [c["metadata"] for c in chunks]

    return {"answer": answer, "sources": sources, "chunks": chunks}


# ---------------------------------------------------------------------------
# CLI: python generator.py
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    from newer_ingest import process_all

    # Step 1 – ingest and embed (idempotent)
    print("[generator] Ingesting documents …\n")
    chunks = process_all()
    embed_and_store(chunks)

    # Step 2 – test retrieval + generation
    test_questions = [
        "What neighborhoods do students look for housing in?",
        "What methods of transportation can I use to get around campus?",
    ]

    for question in test_questions:
        print(f"\n{'─'*60}")
        print(f"Q: {question}\n")
        result = query_llm(question)
        print(result["answer"])
