from typing import Iterable

from utils.logger import get_logger

logger = get_logger("compliance_report")


def generate_compliance_report(
    changes: list[dict],
    impacts: list[dict],
    drafts: list[dict],
) -> str:
    if not changes:
        return "No clause-level changes detected."

    sections = ["COMPLIANCE REPORT", "================="]
    for idx, (change, impact, draft) in enumerate(zip(changes, impacts, drafts), start=1):
        analysis = change.get("llm_analysis") or {}
        sections.append(f"\nChange {idx}: {change.get('document_name')} | Clause {change.get('clause_id')}")
        sections.append(f"Source: Page {change.get('page')} | Similarity: {change.get('similarity', 0.0):.2f}")
        sections.append(f"LLM Description: {analysis.get('what_changed', 'Not available')}")
        sections.append(f"Impact Severity: {impact.get('severity')} | Domains: {', '.join(impact.get('affected_domains', []))}")
        sections.append(f"Financial Impact: {impact.get('financial_impact')}")
        sections.append("Operational Actions:")
        for action in impact.get("operational_changes_required", []):
            sections.append(f"  - {action}")
        sections.append("Suggested Policy Draft Excerpt:")
        sections.append(draft.get("memo", "Draft not generated."))
    logger.info("Compliance report assembled")
    return "\n".join(sections)
