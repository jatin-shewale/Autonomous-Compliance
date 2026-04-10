"""
Document Agent â€” PDF Extractor
â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
Uses pdfplumber to extract RBI documents page by page.
Switching away from PyMuPDF resolves Windows install issues while still preserving
page numbers, metadata, and clean text output for clause splitting.
"""
from pathlib import Path

import pdfplumber

from utils.helpers import clean_text
from utils.logger import get_logger

logger = get_logger("pdf_extractor")


def extract_text_by_page(pdf_path: str | Path) -> list[dict]:
    """
    Extract plain text for each page.
    Returns: [{page_number, text, char_count}]
    """
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        logger.error(f"PDF not found: {pdf_path}")
        return []

    pages = []
    try:
        with pdfplumber.open(str(pdf_path)) as pdf:
            logger.info(f"Extracting {len(pdf.pages)} pages from: {pdf_path.name}")
            for page in pdf.pages:
                raw = page.extract_text() or ""
                cleaned = clean_text(raw)
                if cleaned:
                    pages.append({
                        "page_number": page.page_number,
                        "text": cleaned,
                        "char_count": len(cleaned),
                    })
    except Exception as exc:
        logger.error(f"PDF extraction failed for {pdf_path}: {exc}")
        return []

    total_chars = sum(p["char_count"] for p in pages)
    logger.info(f"Extracted {len(pages)} pages, {total_chars} chars from {pdf_path.name}")
    return pages


def extract_full_text(pdf_path: str | Path) -> str:
    pages = extract_text_by_page(pdf_path)
    return "\n\n".join(f"[PAGE {p['page_number']}]\n{p['text']}" for p in pages)


def extract_metadata(pdf_path: str | Path) -> dict:
    pdf_path = Path(pdf_path)
    try:
        with pdfplumber.open(str(pdf_path)) as pdf:
            meta = pdf.metadata or {}
            return {
                "title": meta.get("Title", pdf_path.stem),
                "author": meta.get("Author", "RBI"),
                "creation_date": meta.get("CreationDate", "Unknown"),
                "page_count": len(pdf.pages),
                "file_name": pdf_path.name,
            }
    except Exception as exc:
        logger.warning(f"Could not read metadata from {pdf_path}: {exc}")
        return {"title": pdf_path.stem, "file_name": pdf_path.name}
