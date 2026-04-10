from typing import Optional

from core.llm_client import call_llm
from config.prompts import POLICY_DRAFT_PROMPT
from utils.logger import get_logger

logger = get_logger("policy_generator")


def generate_policy_update(
    change: dict,
    impact: dict,
    old_policy: Optional[str] = None,
) -> str:
    """
    Generate a ready-to-review policy update memo grounded in the detected change.
    """
    llm_analysis = change.get("llm_analysis") or {}
    change_description = llm_analysis.get("what_changed") or change.get("current_text", "")
    old_policy_text = old_policy or llm_analysis.get("before_value") or "Not available / legacy policy not provided."
    source_reference = (
        f"{change.get('document_name', 'unknown document')} | "
        f"Clause {change.get('clause_id', 'unknown')} | "
        f"Page {change.get('page', 'unknown')}"
    )

    prompt = POLICY_DRAFT_PROMPT.format(
        change_description=change_description,
        old_policy=old_policy_text,
        source_reference=source_reference,
    )
    logger.info(f"Generating policy memo for clause {change.get('clause_id')}")
    return call_llm(prompt, temperature=0.0, max_tokens=1200)
