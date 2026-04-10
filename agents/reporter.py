import json
import os
from datetime import datetime, timezone

from config import REPORTS_DIR

# Maps urgency labels to sort keys
_URGENCY_ORDER = {
    "immediate": 0,
    "30_days": 1,
    "90_days": 2,
    "next_review": 3,
}


class ReportAgent:
    def __init__(self):
        os.makedirs(REPORTS_DIR, exist_ok=True)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def compile(
        self,
        regulation: dict,
        diffs: list,
        impacts: list,
        drafts: list,
    ) -> dict:
        """
        Compile all agent outputs into a structured compliance report,
        persist it as both JSON and Markdown, and return the report dict.

        Parameters
        ----------
        regulation : dict
            Regulation metadata (id, title, date, url, source, …).
        diffs : list
            Change records produced by DiffAgent.
        impacts : list
            Impact records produced by ImpactAgent.
        drafts : list
            Draft amendment records produced by DraftingAgent.

        Returns
        -------
        dict
            The full report dictionary.
        """
        # --- derive summary counts ---
        critical_count = sum(
            1 for i in impacts if i.get("impact_level") == "critical"
        )
        moderate_count = sum(
            1 for i in impacts if i.get("impact_level") == "moderate"
        )

        # unique document names mentioned in the impact matrix
        # Note: impact.document may be a metadata dict (from ImpactMapper) or a string.
        def _extract_doc_name(impact: dict) -> str:
            doc = impact.get("document") or impact.get("document_name") or ""
            if isinstance(doc, dict):
                return doc.get("name", "")
            return str(doc) if doc else ""

        documents_affected = sorted(
            {name for name in (_extract_doc_name(i) for i in impacts) if name}
        )

        # --- timestamps ---
        now = datetime.now(timezone.utc)
        generated_at = now.isoformat()
        timestamp_slug = now.strftime("%Y%m%d_%H%M%S")

        # --- safe filename segment from regulation id ---
        reg_id = str(regulation.get("id", "unknown"))
        safe_id = reg_id.replace("/", "_").replace("\\", "_")[:60]

        # --- build report dict ---
        report = {
            "title": f"Compliance Impact Report \u2014 {regulation.get('title', reg_id)}",
            "generated_at": generated_at,
            "source": regulation.get("source", ""),
            "regulation": {
                "id": regulation.get("id", ""),
                "title": regulation.get("title", ""),
                "date": regulation.get("date", ""),
                "url": regulation.get("url", ""),
            },
            "executive_summary": {
                "total_changes": len(diffs),
                "critical_impacts": critical_count,
                "moderate_impacts": moderate_count,
                "documents_affected": documents_affected,
            },
            "changes": diffs,
            "impact_matrix": impacts,
            "draft_amendments": drafts,
            "priority_actions": sorted(
                drafts,
                key=lambda d: _URGENCY_ORDER.get(d.get("urgency", "next_review"), 99),
            ),
        }

        # --- persist files ---
        base_name = f"report_{safe_id}_{timestamp_slug}"
        json_filename = f"{base_name}.json"
        md_filename = f"{base_name}.md"

        json_path = os.path.join(REPORTS_DIR, json_filename)
        md_path = os.path.join(REPORTS_DIR, md_filename)

        with open(json_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)

        with open(md_path, "w", encoding="utf-8") as fh:
            fh.write(self._to_markdown(report))

        print(f"[Reporter] Report saved: {json_filename}")

        return report

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _to_markdown(self, report: dict) -> str:
        """Convert a compiled report dict to a human-readable Markdown string."""
        lines = []

        # Title
        lines.append(f"# {report.get('title', 'Compliance Impact Report')}")
        lines.append("")

        # Generated / source
        lines.append(f"**Generated:** {report.get('generated_at', '')}")
        source = report.get("source", "")
        if source:
            lines.append(f"**Source:** {source}")
        reg = report.get("regulation", {})
        if reg.get("url"):
            lines.append(f"**Regulation URL:** {reg['url']}")
        lines.append("")

        # Executive Summary
        lines.append("## Executive Summary")
        es = report.get("executive_summary", {})
        lines.append(f"- **Total Changes Detected:** {es.get('total_changes', 0)}")
        lines.append(f"- **Critical Impacts:** {es.get('critical_impacts', 0)}")
        lines.append(f"- **Moderate Impacts:** {es.get('moderate_impacts', 0)}")
        docs = es.get("documents_affected", [])
        if docs:
            lines.append(f"- **Documents Affected:** {', '.join(docs)}")
        else:
            lines.append("- **Documents Affected:** None identified")
        lines.append("")

        # Changes Detected
        lines.append("## Changes Detected")
        changes = report.get("changes", [])
        if changes:
            for idx, change in enumerate(changes, start=1):
                lines.append(f"### Change {idx}")
                lines.append(f"- **Section:** {change.get('section', 'N/A')}")
                lines.append(f"- **Type:** {change.get('change_type', 'N/A')}")
                lines.append(f"- **Significance:** {change.get('significance', 'N/A')}")
                lines.append(f"- **Summary:** {change.get('summary', 'N/A')}")
                lines.append("")
        else:
            lines.append("_No changes detected._")
            lines.append("")

        # Impact Matrix
        lines.append("## Impact Matrix")
        impacts = report.get("impact_matrix", [])
        if impacts:
            for idx, impact in enumerate(impacts, start=1):
                doc = impact.get("document") or {}
                if isinstance(doc, dict):
                    doc_name = doc.get("name", "N/A")
                else:
                    doc_name = str(doc)
                lines.append(f"### Impact {idx}: {doc_name}")
                lines.append(f"- **Impact Level:** {impact.get('impact_level', 'N/A')}")
                urgency = impact.get("deadline_urgency", impact.get("urgency", "N/A"))
                lines.append(f"- **Urgency:** {urgency}")
                lines.append(f"- **Required Action:** {impact.get('required_action', impact.get('action', 'N/A'))}")
                sections = impact.get("affected_sections") or []
                if sections:
                    lines.append(f"- **Affected Sections:** {', '.join(sections)}")
                lines.append("")
        else:
            lines.append("_No impacts identified._")
            lines.append("")

        # Draft Amendments
        lines.append("## Draft Amendments")
        drafts = report.get("draft_amendments", [])
        if drafts:
            for idx, draft in enumerate(drafts, start=1):
                doc_name = draft.get("document", draft.get("document_name", f"Amendment {idx}"))
                lines.append(f"### {idx}. {doc_name}")
                section = draft.get("section", "")
                if section:
                    lines.append(f"**Section:** {section}")
                amendment_text = draft.get("amendment", draft.get("draft_text", draft.get("text", "")))
                if amendment_text:
                    lines.append("")
                    lines.append(amendment_text)
                lines.append("")
        else:
            lines.append("_No draft amendments generated._")
            lines.append("")

        # Priority Actions
        lines.append("## Priority Actions")
        priority_actions = report.get("priority_actions", [])
        if priority_actions:
            for idx, action in enumerate(priority_actions, start=1):
                doc_name = action.get("document", action.get("document_name", ""))
                urgency = action.get("urgency", "N/A")
                required_action = action.get("required_action", action.get("action", "N/A"))
                label = f"{doc_name} — " if doc_name else ""
                lines.append(f"{idx}. **[{urgency.upper()}]** {label}{required_action}")
        else:
            lines.append("_No priority actions identified._")
        lines.append("")

        return "\n".join(lines)
