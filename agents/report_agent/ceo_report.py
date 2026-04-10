from typing import Iterable

from core.llm_client import call_llm
from config.prompts import CEO_REPORT_PROMPT
from utils.logger import get_logger

logger = get_logger("ceo_report")


def _format_change_text(changes: Iterable[dict]) -> str:
    lines = []
    for change in changes:
        analysis = change.get("llm_analysis") or {}
        title = f"{change.get('document_name')} | Clause {change.get('clause_id')}"
        summary = analysis.get("what_changed") or change.get("current_text", "Change detected.")
        severity = change.get("llm_analysis", {}).get("change_type", "update").replace("_", " ")
        lines.append(f"- {title}: {summary} [{severity}]")
    return "\n".join(lines)


def _format_impact_summary(impacts: Iterable[dict]) -> str:
    lines = []
    for impact in impacts:
        domains = ", ".join(impact.get("affected_domains", []))
        lines.append(
            f"- Severity {impact.get('severity')}: {impact.get('financial_impact')} "
            f"(Domains: {domains}; Deadline: {impact.get('deadline')})"
        )
    return "\n".join(lines)


def generate_ceo_brief(changes: list[dict], impacts: list[dict]) -> str:
    """
    Produce an executive briefing that ties the regulatory change to business impact.
    """
    if not changes:
        return "No regulatory changes detected in the latest cycle."

    change_summary = _format_change_text(changes)
    impact_summary = _format_impact_summary(impacts)

    prompt = CEO_REPORT_PROMPT.format(
        changes_summary=change_summary,
        impact_summary=impact_summary,
    )

    logger.info("Generating CEO-level briefing")
    return call_llm(prompt, temperature=0.0, max_tokens=800)
