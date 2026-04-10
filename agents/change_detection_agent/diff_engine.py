"""
Change Detection Agent — Diff Engine
──────────────────────────────────────
Compares current vs previous ChromaDB collections.
Uses cosine similarity to find changed clauses,
then calls LLM for semantic understanding of the change.
"""
from config.settings import (
    CHROMA_COLLECTION_CURRENT,
    CHROMA_COLLECTION_PREVIOUS,
    SIMILARITY_THRESHOLD,
)
from core.vector_store import get_all_chunks, query_collection
from core.retriever import embed_text
from core.llm_client import call_llm
from config.prompts import CHANGE_DETECTION_PROMPT
from utils.helpers import safe_json_parse
from utils.logger import get_logger
import numpy as np

logger = get_logger("diff_engine")


def cosine_similarity(a: list[float], b: list[float]) -> float:
    a, b = np.array(a), np.array(b)
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / norm) if norm > 0 else 0.0


def _clause_key(chunk: dict) -> tuple[str, str]:
    metadata = chunk.get("metadata", {})
    return (
        str(metadata.get("document_name", "unknown")),
        str(metadata.get("clause_id", "unknown")),
    )


def _build_added_changes(chunks: list[dict]) -> list[dict]:
    seen = set()
    added = []
    for chunk in chunks:
        key = _clause_key(chunk)
        if key in seen:
            continue
        seen.add(key)
        added.append({
            "type": "added",
            "clause_id": chunk["metadata"].get("clause_id"),
            "document_name": chunk["metadata"].get("document_name"),
            "page": chunk["metadata"].get("page", 0),
            "previous_text": "",
            "current_text": chunk["text"],
            "similarity": 0.0,
            "llm_analysis": None,
        })
    return added


def find_changed_clauses() -> list[dict]:
    """
    Core diff algorithm:
    1. Get all chunks from PREVIOUS collection
    2. For each previous chunk, find nearest match in CURRENT
    3. If similarity < threshold → clause changed
    4. Call LLM to describe the semantic change

    Returns: list of change dicts
    """
    current_chunks = get_all_chunks(CHROMA_COLLECTION_CURRENT)
    if not current_chunks:
        logger.warning("No current version found in ChromaDB")
        return []

    previous_chunks = get_all_chunks(CHROMA_COLLECTION_PREVIOUS)
    if not previous_chunks:
        logger.warning("No previous version found; treating current snapshot as newly added content.")
        added_changes = _build_added_changes(current_chunks)
        logger.info(
            "Detected %d changes (0 modified, %d added, 0 removed)",
            len(added_changes),
            len(added_changes),
        )
        return added_changes

    logger.info(f"Diffing: {len(previous_chunks)} previous chunks vs {len(current_chunks)} current chunks")

    changes = []

    for prev_chunk in previous_chunks:
        clause_id = prev_chunk["metadata"].get("clause_id", "unknown")
        doc_name = prev_chunk["metadata"].get("document_name", "unknown")
        page = prev_chunk["metadata"].get("page", 0)

        # Find nearest current chunk using the previous chunk's embedding
        prev_embedding = prev_chunk["embedding"]
        nearest = query_collection(CHROMA_COLLECTION_CURRENT, prev_embedding, n_results=1)

        if not nearest:
            # Clause completely removed
            changes.append({
                "type": "removed",
                "clause_id": clause_id,
                "document_name": doc_name,
                "page": page,
                "previous_text": prev_chunk["text"],
                "current_text": "",
                "similarity": 0.0,
                "llm_analysis": None,
            })
            continue

        similarity = 1 - nearest[0]["distance"]

        if similarity < SIMILARITY_THRESHOLD:
            logger.info(f"Change detected: clause {clause_id} (similarity={similarity:.3f})")

            # Call LLM for semantic diff
            llm_analysis = _llm_semantic_diff(
                previous_text=prev_chunk["text"],
                current_text=nearest[0]["text"],
                document_name=doc_name,
                page_number=str(page),
                clause_id=clause_id,
            )

            changes.append({
                "type": "modified",
                "clause_id": clause_id,
                "document_name": doc_name,
                "page": page,
                "previous_text": prev_chunk["text"],
                "current_text": nearest[0]["text"],
                "similarity": round(similarity, 4),
                "matched_clause_id": nearest[0]["metadata"].get("clause_id"),
                "llm_analysis": llm_analysis,
            })

    # Detect added clauses (in current but not in previous)
    prev_ids = {_clause_key(c) for c in previous_chunks}
    for curr_chunk in current_chunks:
        curr_clause_id = curr_chunk["metadata"].get("clause_id")
        curr_key = _clause_key(curr_chunk)
        if curr_clause_id and curr_key not in prev_ids:
            changes.append({
                "type": "added",
                "clause_id": curr_clause_id,
                "document_name": curr_chunk["metadata"].get("document_name"),
                "page": curr_chunk["metadata"].get("page", 0),
                "previous_text": "",
                "current_text": curr_chunk["text"],
                "similarity": 0.0,
                "llm_analysis": None,
            })

    logger.info(f"Detected {len(changes)} changes ({sum(1 for c in changes if c['type']=='modified')} modified, "
                f"{sum(1 for c in changes if c['type']=='added')} added, "
                f"{sum(1 for c in changes if c['type']=='removed')} removed)")
    return changes


def _llm_semantic_diff(
    previous_text: str,
    current_text: str,
    document_name: str,
    page_number: str,
    clause_id: str,
) -> dict | None:
    """Call LLM to get structured semantic diff of two clause texts."""
    prompt = CHANGE_DETECTION_PROMPT.format(
        previous_text=previous_text[:1500],
        current_text=current_text[:1500],
        document_name=document_name,
        page_number=page_number,
        clause_id=clause_id,
    )
    raw = call_llm(prompt, temperature=0.0, max_tokens=600)
    result = safe_json_parse(raw)
    if not result:
        logger.warning(f"LLM diff parse failed for clause {clause_id}")
    return result
