from __future__ import annotations

from config.constants import BUSINESS_DOMAINS
from agents.impact_agent.rules_engine import (
    detect_deadline,
    determine_severity,
    estimate_financial_impact,
    risk_if_ignored,
    suggest_operational_changes,
)
from utils.logger import get_logger

logger = get_logger("impact_mapper")


def _detect_domains(text: str) -> list[str]:
    lowered = text.lower()
    hits = {
        domain
        for domain, keywords in BUSINESS_DOMAINS.items()
        if any(keyword.lower() in lowered for keyword in keywords)
    }
    if not hits:
        hits.add("lending")
    return sorted(list(hits))


def map_change_to_impact(change: dict) -> dict:
    llm_analysis = change.get("llm_analysis") or {}
    description = llm_analysis.get("what_changed") or change.get("current_text", "")
    severity = determine_severity(description)
    domains = _detect_domains(description)
    operations = suggest_operational_changes(description, domains)
    deadline = detect_deadline(description)
    financial_impact = estimate_financial_impact(description)
    confidence = llm_analysis.get("confidence") or change.get("similarity") or 0.0

    impact = {
        "change_id": f"{change.get('document_name')}_clause_{change.get('clause_id')}",
        "affected_domains": domains,
        "severity": severity,
        "financial_impact": financial_impact,
        "operational_changes_required": operations,
        "deadline": deadline,
        "risk_if_ignored": risk_if_ignored(severity),
        "confidence": round(confidence, 2),
        "source": {
            "document": change.get("document_name"),
            "clause": change.get("clause_id"),
            "page": change.get("page"),
        },
    }
    logger.debug(f"Impact mapped for clause {change.get('clause_id')}: severity={severity}")
    return impact
