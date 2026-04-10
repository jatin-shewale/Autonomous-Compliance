"""
Chunking Agent — Chunker
─────────────────────────
Uses LangChain's RecursiveCharacterTextSplitter (via the standalone
`langchain_text_splitters` package) to create overlapping chunks
suitable for embedding.
Each chunk carries full source metadata for citation.
"""
from hashlib import sha1
from uuid import uuid4
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config.settings import CHUNK_SIZE, CHUNK_OVERLAP
from utils.logger import get_logger

logger = get_logger("chunker")

_splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", " ", ""],
    length_function=len,
)


def chunk_clauses(clauses: list[dict], page_map: dict[str, int] | None = None) -> list[dict]:
    """
    Take clause-level dicts and split them into embedding-ready chunks.

    Input:  [{clause_id, heading, content, document_name, ...}]
    Output: [{id, text, metadata}] — ready for upsert_chunks()

    metadata includes: document_name, clause_id, page, chunk_index
    """
    all_chunks = []

    for clause in clauses:
        clause_id = clause.get("clause_id", "unknown")
        doc_name = clause.get("document_name", "unknown")
        content = clause.get("content", "")
        heading = clause.get("heading", "")
        page = clause.get("page", page_map.get(clause_id, 0) if page_map else 0)

        if not content.strip():
            continue

        # Prepend heading to each chunk so context isn't lost
        full_text = f"{heading}\n{content}" if heading else content
        sub_chunks = _splitter.split_text(full_text)

        for idx, chunk_text in enumerate(sub_chunks):
            digest = sha1(chunk_text.encode("utf-8", errors="ignore")).hexdigest()[:8]
            chunk_id = (
                f"{doc_name}__clause_{clause_id}__chunk_{idx}_{digest}_{uuid4().hex[:6]}"
            )
            all_chunks.append({
                "id": chunk_id,
                "text": chunk_text,
                "metadata": {
                    "document_name": doc_name,
                    "clause_id": str(clause_id),
                    "chunk_index": idx,
                    "page": page,
                    "heading": heading,
                },
            })

    logger.info(f"Created {len(all_chunks)} chunks from {len(clauses)} clauses")
    return all_chunks


def chunk_raw_pages(pages: list[dict], doc_name: str) -> list[dict]:
    """
    Fallback: chunk raw page text (when clause detection fails).
    Input: [{page_number, text}]
    """
    all_chunks = []
    for page in pages:
        page_num = page["page_number"]
        sub_chunks = _splitter.split_text(page["text"])
        for idx, chunk_text in enumerate(sub_chunks):
            digest = sha1(chunk_text.encode("utf-8", errors="ignore")).hexdigest()[:8]
            chunk_id = (
                f"{doc_name}__page_{page_num}__chunk_{idx}_{digest}_{uuid4().hex[:6]}"
            )
            all_chunks.append({
                "id": chunk_id,
                "text": chunk_text,
                "metadata": {
                    "document_name": doc_name,
                    "clause_id": f"p{page_num}",
                    "chunk_index": idx,
                    "page": page_num,
                    "heading": f"Page {page_num}",
                },
            })
    logger.info(f"Created {len(all_chunks)} page-level chunks for '{doc_name}'")
    return all_chunks
