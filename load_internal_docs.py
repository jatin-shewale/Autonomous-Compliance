"""
load_internal_docs.py

Standalone script to walk INTERNAL_DOCS_DIR, extract text from PDF/.txt/.md files,
and ingest each document into the ComplianceVectorStore internal_docs collection.
"""

import os
import sys

# Force UTF-8 stdout for Windows console compatibility
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from agents.extractor import PDFExtractor
from db.vectorstore import ComplianceVectorStore
from config import CHROMA_PERSIST_DIR, INTERNAL_DOCS_DIR, EMBEDDING_MODEL


# Mapping of parent folder names to document type strings
_FOLDER_TYPE_MAP = {
    "policies": "policy",
    "contracts": "contract",
    "products": "product",
}


def infer_doc_type(file_path: str) -> str:
    """Infer the document type from the immediate parent folder name.

    Mapping:
        "policies"  -> "policy"
        "contracts" -> "contract"
        "products"  -> "product"
        <anything else> -> "policy"  (default)

    Args:
        file_path: Absolute or relative path to the document file.

    Returns:
        A lowercase document-type string.
    """
    parent_folder = os.path.basename(os.path.dirname(file_path))
    return _FOLDER_TYPE_MAP.get(parent_folder.lower(), "policy")


def load_documents() -> None:
    """Walk INTERNAL_DOCS_DIR, extract text, and ingest every document found.

    Supported file types:
        - .pdf  – text extracted via PDFExtractor.extract_text
        - .txt  – read as plain UTF-8 text
        - .md   – read as plain UTF-8 text

    Files that yield empty text after extraction are skipped.
    Progress is printed for each file processed, along with a final count.
    """
    store = ComplianceVectorStore(
        persist_dir=CHROMA_PERSIST_DIR,
        embedding_model=EMBEDDING_MODEL,
    )
    extractor = PDFExtractor()

    ingested_count = 0

    for dirpath, _dirnames, filenames in os.walk(INTERNAL_DOCS_DIR):
        for filename in filenames:
            file_path = os.path.join(dirpath, filename)
            ext = os.path.splitext(filename)[1].lower()

            # Only handle supported file types
            if ext not in (".pdf", ".txt", ".md"):
                continue

            # Extract text based on file type
            if ext == ".pdf":
                text = extractor.extract_text(file_path)
            else:  # .txt or .md
                try:
                    with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
                        text = fh.read()
                except Exception as e:
                    print(f"[Loader] Could not read '{file_path}': {e}")
                    continue

            # Skip empty documents
            if not text or not text.strip():
                print(f"[Loader] Skipping empty file: {file_path}")
                continue

            # Build metadata and ingest
            metadata = {
                "name": filename,
                "path": os.path.abspath(file_path),
                "type": infer_doc_type(file_path),
            }

            store.ingest_internal_doc(text, metadata)
            ingested_count += 1
            print(f"[Loader] Ingested ({ingested_count}): {file_path}  [type={metadata['type']}]")

    print(f"\n[Loader] Done. Total documents ingested: {ingested_count}")


if __name__ == "__main__":
    load_documents()
