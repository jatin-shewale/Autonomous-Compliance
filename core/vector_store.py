from typing import List, Optional
import chromadb
from chromadb.config import Settings
from config.settings import CHROMA_PERSIST_DIR, CHROMA_COLLECTION_CURRENT, CHROMA_COLLECTION_PREVIOUS
from utils.logger import get_logger

logger = get_logger("vector_store")

_chroma_client: Optional[chromadb.PersistentClient] = None


def get_chroma_client() -> chromadb.PersistentClient:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(
            path=CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False),
        )
        logger.info(f"ChromaDB initialized at {CHROMA_PERSIST_DIR}")
    return _chroma_client


def get_or_create_collection(name: str) -> chromadb.Collection:
    client = get_chroma_client()
    collection = client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},
    )
    logger.debug(f"Collection '{name}' ready, count={collection.count()}")
    return collection


def upsert_chunks(
    collection_name: str,
    chunks: List[dict],  # each: {id, text, embedding, metadata}
) -> None:
    """
    Upsert document chunks into ChromaDB.
    chunks must have: id (str), text (str), embedding (list[float]), metadata (dict)
    """
    collection = get_or_create_collection(collection_name)
    ids = [c["id"] for c in chunks]
    documents = [c["text"] for c in chunks]
    embeddings = [c["embedding"] for c in chunks]
    metadatas = [c["metadata"] for c in chunks]

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    logger.info(f"Upserted {len(chunks)} chunks -> collection '{collection_name}'")


def query_collection(
    collection_name: str,
    query_embedding: List[float],
    n_results: int = 5,
) -> List[dict]:
    """
    Query ChromaDB and return top-n matching chunks with metadata.
    Returns list of {text, metadata, distance, id}
    """
    collection = get_or_create_collection(collection_name)
    if collection.count() == 0:
        logger.warning(f"Collection '{collection_name}' is empty — no results")
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"],
    )
    output = []
    for i, doc in enumerate(results["documents"][0]):
        output.append({
            "text": doc,
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i],
            "id": results["ids"][0][i],
        })
    return output


def get_all_chunks(collection_name: str) -> List[dict]:
    """Retrieve every chunk from a collection — used for clause diffing."""
    collection = get_or_create_collection(collection_name)
    if collection.count() == 0:
        return []
    try:
        results = collection.get(include=["documents", "metadatas", "embeddings"])
    except chromadb.errors.InternalError as exc:
        logger.warning(
            "ChromaDB internal issue fetching chunks for '%s'; assuming empty. Error: %s",
            collection_name,
            exc,
        )
        return []
    output = []
    for i, doc in enumerate(results["documents"]):
        output.append({
            "id": results["ids"][i],
            "text": doc,
            "metadata": results["metadatas"][i],
            "embedding": results["embeddings"][i],
        })
    return output


def rotate_collections() -> None:
    """
    Move current -> previous before loading a new version.
    Deletes old 'previous', renames 'current' to 'previous'.
    """
    client = get_chroma_client()
    existing = [c.name for c in client.list_collections()]

    if CHROMA_COLLECTION_PREVIOUS in existing:
        client.delete_collection(CHROMA_COLLECTION_PREVIOUS)
        logger.info("Deleted old 'previous' collection")

    if CHROMA_COLLECTION_CURRENT in existing:
        current_data = get_all_chunks(CHROMA_COLLECTION_CURRENT)
        if current_data:
            upsert_chunks(CHROMA_COLLECTION_PREVIOUS, current_data)
            logger.info(f"Rotated {len(current_data)} chunks: current -> previous")
        client.delete_collection(CHROMA_COLLECTION_CURRENT)
