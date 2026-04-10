from typing import List

from core.llm_client import call_llm
from core.retriever import format_context_for_llm
from config.prompts import VALIDATION_PROMPT
from utils.helpers import safe_json_parse
from utils.logger import get_logger

logger = get_logger("fact_checker")


def validate_with_context(generated_output: str, context_chunks: List[dict]) -> dict:
    context_str = format_context_for_llm(context_chunks) or "No grounded context available."
    prompt = VALIDATION_PROMPT.format(
        generated_output=generated_output,
        source_chunks=context_str,
    )

    logger.debug("Validating generated output against retrieved context")
    raw = call_llm(prompt, temperature=0.0, max_tokens=400)
    parsed = safe_json_parse(raw)
    if not parsed:
        logger.warning("Validation LLM response could not be parsed to JSON")
        return {
            "verdict": "FAIL",
            "confidence": 0.0,
            "hallucinations_found": ["Validation model refused to respond"],
            "unsupported_claims": [],
            "corrected_claims": {},
        }
    return parsed
