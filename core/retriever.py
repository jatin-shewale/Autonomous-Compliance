from __future__ import annotations

from typing import List, Optional

from sentence_transformers import SentenceTransformer

from config.settings import EMBEDDING_MODEL, RAG_TOP_K
from core.vector_store import query_collection
from utils.logger import get_logger

logger = get_logger("retriever")

_embedder: SentenceTransformer | None = None


def get_embedder() -> SentenceTransformer:
    global _embedder
    if _embedder is None:
        _embedder = SentenceTransformer(EMBEDDING_MODEL)
        logger.info(f"Loaded embedding model: {EMBEDDING_MODEL}")
    return _embedder


def embed_text(text: str) -> List[float]:
    """Embed a single string."""
    model = get_embedder()
    vector = model.encode(text, show_progress_bar=False, convert_to_numpy=True)
    return vector.tolist()


def embed_batch(texts: List[str]) -> List[List[float]]:
    """Embed multiple strings at once."""
    model = get_embedder()
    vectors = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
    return [vec.tolist() for vec in vectors]


def retrieve_relevant_chunks(
    query: str,
    collection_name: str,
    n_results: Optional[int] = None,
) -> List[dict]:
    """
    Perform RAG retrieval using sentence-transformer embeddings and ChromaDB.
    """
    n_results = n_results or RAG_TOP_K
    logger.debug(f"Retrieving top-{n_results} chunks for query: {query[:80]}...")
    query_embedding = embed_text(query)
    chunks = query_collection(collection_name, query_embedding, n_results)

    for chunk in chunks:
        chunk["similarity"] = round(1 - chunk["distance"], 4)

    if chunks:
        logger.debug(f"Top similarity: {chunks[0]['similarity']}")
    return chunks


def format_context_for_llm(chunks: List[dict]) -> str:
    """Format retrieved chunks into a grounded context string for LLM prompts."""
    parts = []
    for idx, chunk in enumerate(chunks, 1):
        meta = chunk["metadata"]
        source_ref = (
            f"[Source {idx}: {meta.get('document_name', 'unknown')}, "
            f"Page {meta.get('page', '?')}, "
            f"Clause {meta.get('clause_id', '?')} | similarity={chunk.get('similarity', 0):.2f}]"
        )
        parts.append(f"{source_ref}\n{chunk['text']}")
    return "\n\n---\n\n".join(parts)
