"""
Chunking Agent — Embedder
──────────────────────────
Takes chunks, generates embeddings via OpenAI, stores in ChromaDB.
Batches requests to stay within token limits.
"""
from typing import List
from core.retriever import embed_batch
from core.vector_store import upsert_chunks, rotate_collections
from config.settings import CHROMA_COLLECTION_CURRENT
from utils.logger import get_logger

logger = get_logger("embedder")

BATCH_SIZE = 50  # embed 50 chunks at a time


def embed_and_store(
    chunks: list[dict],
    collection_name: str = CHROMA_COLLECTION_CURRENT,
    rotate: bool = False,
) -> int:
    """
    Embed all chunks and upsert into ChromaDB.

    Args:
        chunks: output from chunker.chunk_clauses()
        collection_name: target ChromaDB collection
        rotate: if True, rotate current→previous before storing

    Returns: number of chunks stored
    """
    if not chunks:
        logger.warning("No chunks to embed")
        return 0

    if rotate:
        logger.info("Rotating collections: current -> previous")
        rotate_collections()

    # Batch embed
    texts = [c["text"] for c in chunks]
    all_embeddings: List[List[float]] = []

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        logger.info(f"Embedding batch {i//BATCH_SIZE + 1} / {(len(texts)-1)//BATCH_SIZE + 1} ({len(batch)} chunks)")
        embeddings = embed_batch(batch)
        all_embeddings.extend(embeddings)

    # Attach embeddings to chunks
    for chunk, embedding in zip(chunks, all_embeddings):
        chunk["embedding"] = embedding

    upsert_chunks(collection_name, chunks)
    logger.info(f"Successfully stored {len(chunks)} embedded chunks in '{collection_name}'")
    return len(chunks)
