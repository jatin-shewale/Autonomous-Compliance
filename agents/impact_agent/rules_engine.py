import re
from typing import Iterable

from config.constants import (
    DEADLINE_PATTERNS,
    FINANCIAL_INDICATOR_KEYWORDS,
    HIGH_IMPACT_KEYWORDS,
    LOW_IMPACT_KEYWORDS,
    MEDIUM_IMPACT_KEYWORDS,
)
from utils.logger import get_logger

logger = get_logger("rules_engine")

DOMAIN_ACTION_TEMPLATES = {
    "lending": [
        "Refresh rate tables and EMI calculator configurations",
        "Notify loan pricing desk to align spreads",
    ],
    "kyc": [
        "Update onboarding and refresh KYC questionnaires",
        "Alert fraud and onboarding teams of new verification requirements",
    ],
    "payments": [
        "Reconfigure payment rails or transaction limits",
        "Coordinate with clearing partners about new settlement rules",
    ],
    "deposits": [
        "Adjust deposit product disclosures and interest crediting logic",
        "Reprice savings/Fd product references in customer touchpoints",
    ],
    "forex": [
        "Brief forex operations and trade desks on new limits",
        "Update front-office systems with revised remittance caps",
    ],
    "capital": [
        "Align treasury risk models with revised capital adequacy norms",
        "Re-run capital planning stress tests if required",
    ],
}


def determine_severity(text: str) -> str:
    lowered = text.lower()
    if any(keyword in lowered for keyword in HIGH_IMPACT_KEYWORDS):
        return "HIGH"
    if any(keyword in lowered for keyword in LOW_IMPACT_KEYWORDS):
        return "LOW"
    if any(keyword in lowered for keyword in MEDIUM_IMPACT_KEYWORDS):
        return "MEDIUM"
    return "MEDIUM"


def estimate_financial_impact(text: str) -> str:
    lowered = text.lower()
    percent_match = re.search(r"(-?\d+(?:\.\d+)?)\s*%\s*(increase|decrease|rise|drop|lower|higher)?", lowered)
    if percent_match and "interest rate" in lowered:
        value = percent_match.group(1)
        direction = percent_match.group(2) or "change"
        return f"Interest rate {direction} of {value}% may reshape lending revenue (approx.)"

    money_match = re.search(r"(?:rs\.?|₹)\s?([\d,]+(?:\.\d+)?)", text)
    if money_match:
        amount = money_match.group(1).replace(",", "")
        return f"Regulatory exposure managing around ₹{amount} across the affected portfolio."

    for keyword in FINANCIAL_INDICATOR_KEYWORDS:
        if keyword in lowered:
            return f"Potential {keyword} impact; finance team to size the movement."
    return "Requires finance analysis to quantify the impact."


def suggest_operational_changes(text: str, domains: Iterable[str]) -> list[str]:
    lowered = text.lower()
    actions = []
    if "interest rate" in lowered or "lending cap" in lowered:
        actions.append("Reprice affected loan products and run profitability simulations.")
        actions.append("Sync with treasury to adjust hedging/ALM tools.")
    for domain in domains:
        template = DOMAIN_ACTION_TEMPLATES.get(domain)
        if template:
            actions.extend(template)
    if not actions:
        actions.append("Document the change in the compliance register and notify impacted teams.")
    return actions


def detect_deadline(text: str) -> str:
    for pattern in DEADLINE_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(0)
    return "Not specified"


def risk_if_ignored(severity: str) -> str:
    return {
        "HIGH": "Regulatory penalties or enforcement action plus reputational damage.",
        "MEDIUM": "Audit findings and customer churn if deadlines slip.",
        "LOW": "Minor operational discomfort; monitor through compliance logs.",
    }.get(severity, "Requires compliance monitoring.")
