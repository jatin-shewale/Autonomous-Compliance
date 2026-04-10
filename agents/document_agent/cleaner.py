"""
Document Agent — Cleaner
─────────────────────────
Post-process extracted PDF text to:
- Remove headers/footers (RBI letterhead, page numbers)
- Identify clause boundaries
- Normalize whitespace
"""
import re
from utils.logger import get_logger

logger = get_logger("cleaner")


# Common RBI document noise patterns to strip
NOISE_PATTERNS = [
    r"Reserve Bank of India\s*\n",
    r"www\.rbi\.org\.in\s*\n?",
    r"^\s*-\s*\d+\s*-\s*$",                    # "- 12 -" page numbers
    r"DCBR\.BPD\.Cir\.No\.\d+.*?\n",           # RBI circular reference lines
    r"RBI/\d{4}-\d{2}/\d+\s*\n",               # RBI document numbers
    r"(Master Circular|Master Direction).*?\n", # repeated headers
]


def clean_rbi_text(text: str) -> str:
    """Apply all cleaning rules to raw extracted text."""
    for pattern in NOISE_PATTERNS:
        text = re.sub(pattern, "", text, flags=re.MULTILINE | re.IGNORECASE)
    # Normalize whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def split_into_clauses(text: str, document_name: str = "doc") -> list[dict]:
    """
    Split document text into clause-level chunks.
    Detects patterns like:
      1.1  Introduction
      (a)  Sub-clause
      Section 4 — Interest Rates
    Returns: [{clause_id, heading, content, document_name}]
    """
    # Clause pattern: starts with number like 1, 1.1, 1.1.1 or (a), (i)
    clause_pattern = re.compile(
        r"^(\d+\.?\d*\.?\d*|\([a-z]+\)|[A-Z][A-Z\s]{2,}:)\s+",
        re.MULTILINE,
    )

    clauses = []
    splits = list(clause_pattern.finditer(text))

    if not splits:
        # Fallback: treat whole text as one clause
        return [{"clause_id": "1", "heading": "Full Document", "content": text, "document_name": document_name}]

    for i, match in enumerate(splits):
        start = match.start()
        end = splits[i + 1].start() if i + 1 < len(splits) else len(text)
        clause_text = text[start:end].strip()
        clause_id = match.group(1).strip().rstrip(".")

        # First line as heading
        lines = clause_text.split("\n")
        heading = lines[0].strip()[:100]
        content = "\n".join(lines[1:]).strip() if len(lines) > 1 else clause_text

        if len(content) > 30:  # skip tiny fragments
            clauses.append({
                "clause_id": clause_id,
                "heading": heading,
                "content": content,
                "document_name": document_name,
            })

    logger.info(f"Split '{document_name}' into {len(clauses)} clauses")
    return clauses