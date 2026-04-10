"""
ChromaDB-backed vector store for compliance regulations and internal documents.
"""

from __future__ import annotations

from typing import Any

import chromadb
from langchain_community.embeddings import HuggingFaceEmbeddings

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:  # pragma: no cover - fallback for older LangChain
    from langchain.text_splitter import RecursiveCharacterTextSplitter


class ComplianceVectorStore:
    """Persistent ChromaDB vector store with two collections:
    - ``regulations``  – RBI/SEBI circulars and other regulatory texts.
    - ``internal_docs`` – Bank's internal policy and procedure documents.
    """

    def __init__(
        self,
        persist_dir: str = "./chroma_db",
        embedding_model: str = "sentence-transformers/all-mpnet-base-v2",
    ) -> None:
        # Persistent ChromaDB client – data survives process restarts
        self.client = chromadb.PersistentClient(path=persist_dir)

        # Sentence-transformer embeddings via LangChain community wrapper
        self.embeddings = HuggingFaceEmbeddings(model_name=embedding_model)

        # Text splitter shared by both ingest methods
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
        )

        # Create-or-get named collections
        self.regulations_col = self.client.get_or_create_collection(
            name="regulations",
            metadata={"hnsw:space": "cosine"},
        )
        self.internal_docs_col = self.client.get_or_create_collection(
            name="internal_docs",
            metadata={"hnsw:space": "cosine"},
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _embed(self, texts: list[str]) -> list[list[float]]:
        """Return dense embedding vectors for a list of text strings."""
        return self.embeddings.embed_documents(texts)

    # ------------------------------------------------------------------
    # Ingestion
    # ------------------------------------------------------------------

    def ingest_regulation(self, text: str, metadata: dict[str, Any]) -> None:
        """Chunk *text* and upsert every chunk into the ``regulations`` collection.

        Args:
            text: Full text of the regulation circular.
            metadata: Must contain keys ``circular_ref``, ``source``, ``date``,
                      ``subject``.  Extra keys are stored as-is.
        """
        circular_ref: str = metadata["circular_ref"]
        chunks: list[str] = self.splitter.split_text(text)

        ids = [f"{circular_ref}_{i}" for i in range(len(chunks))]
        embeddings = self._embed(chunks)

        # ChromaDB upsert accepts a list of per-document metadata dicts
        metadatas = [metadata for _ in chunks]

        self.regulations_col.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )

    def ingest_internal_doc(self, text: str, metadata: dict[str, Any]) -> None:
        """Chunk *text* and upsert every chunk into the ``internal_docs`` collection.

        Args:
            text: Full text of the internal document.
            metadata: Must contain keys ``name``, ``path``, ``type``.
                      Extra keys are stored as-is.
        """
        name: str = metadata["name"]
        chunks: list[str] = self.splitter.split_text(text)

        ids = [f"{name}_{i}" for i in range(len(chunks))]
        embeddings = self._embed(chunks)
        metadatas = [metadata for _ in chunks]

        self.internal_docs_col.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas,
        )

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def find_previous_version(self, circular_ref: str) -> str:
        """Retrieve regulation chunks related to *circular_ref*.

        Embeds *circular_ref* as a query, fetches up to 5 nearest results from
        the ``regulations`` collection, and optionally narrows by the
        ``circular_ref`` metadata field when the collection supports filtering.

        Returns:
            A single string formed by joining all retrieved document chunks.
        """
        query_embedding = self.embeddings.embed_query(circular_ref)

        # Attempt a filtered query first; fall back to unfiltered if ChromaDB
        # raises an error (e.g., collection is empty or filter unsupported).
        try:
            results = self.regulations_col.query(
                query_embeddings=[query_embedding],
                n_results=5,
                where={"circular_ref": {"$eq": circular_ref}},
            )
        except Exception:
            results = self.regulations_col.query(
                query_embeddings=[query_embedding],
                n_results=5,
            )

        documents: list[str] = []
        if results and results.get("documents"):
            for doc_list in results["documents"]:
                if doc_list:
                    documents.extend(doc_list)

        return "\n\n".join(documents)

    def find_affected_docs(
        self, change_text: str, k: int = 10
    ) -> list[dict[str, Any]]:
        """Find internal documents most semantically similar to *change_text*.

        Args:
            change_text: Description or excerpt of a regulatory change.
            k: Maximum number of results to return (default 10).

        Returns:
            A list of dicts, each with keys:
            - ``content``  – the matched document chunk text.
            - ``metadata`` – the stored metadata dict for that chunk.
            - ``distance`` – the cosine distance (lower = more similar).
        """
        query_embedding = self.embeddings.embed_query(change_text)

        results = self.internal_docs_col.query(
            query_embeddings=[query_embedding],
            n_results=k,
        )

        affected: list[dict[str, Any]] = []
        if not results or not results.get("documents"):
            return affected

        doc_lists = results["documents"][0]
        meta_lists = results["metadatas"][0] if results.get("metadatas") else [{}] * len(doc_lists)
        dist_lists = results["distances"][0] if results.get("distances") else [None] * len(doc_lists)

        for content, meta, dist in zip(doc_lists, meta_lists, dist_lists):
            affected.append(
                {
                    "content": content,
                    "metadata": meta,
                    "distance": dist,
                }
            )

        return affected
