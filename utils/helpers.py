import re
import json
from typing import Any
from utils.logger import get_logger

logger = get_logger("helpers")


def safe_json_parse(text: str) -> dict | list | None:
    """Robustly parse JSON even if LLM wraps it in markdown fences."""
    # Strip ```json ... ``` fences
    text = re.sub(r"```json\s*", "", text)
    text = re.sub(r"```\s*", "", text)
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        logger.warning(f"JSON parse failed: {e}. Raw text: {text[:200]}")
        return None


def truncate_text(text: str, max_chars: int = 3000) -> str:
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + f"\n... [truncated {len(text) - max_chars} chars]"


def clean_text(text: str) -> str:
    """Remove excess whitespace, page numbers, headers from extracted PDF text."""
    # Remove page number patterns like "Page 1 of 12"
    text = re.sub(r"Page\s+\d+\s+of\s+\d+", "", text, flags=re.IGNORECASE)
    # Collapse multiple newlines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Collapse multiple spaces
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def extract_clause_id(text: str) -> str:
    """Try to extract a clause number like '4.2' or 'Section 3' from the start of text."""
    match = re.match(r"^(\d+\.?\d*\.?\d*|Section\s+\d+)", text.strip())
    if match:
        return match.group(1)
    return "unknown"


def severity_emoji(severity: str) -> str:
    return {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}.get(severity.upper(), "⚪")