from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

from agents.change_detection_agent import diff_engine
from agents.chunking_agent import chunker, embedder
from agents.crawler_agent.ai_scraper import fetch_regulator_updates
from agents.crawler_agent.crawler import crawl_and_download, get_sample_docs
from agents.document_agent.cleaner import clean_rbi_text, split_into_clauses
from agents.document_agent.pdf_extractor import extract_text_by_page
from agents.draft_agent.policy_generator import generate_policy_update
from agents.impact_agent.mapper import map_change_to_impact
from agents.report_agent.ceo_report import generate_ceo_brief
from agents.report_agent.compliance_report import generate_compliance_report
from agents.validation_agent.fact_checker import validate_with_context
from config.settings import (
    CHROMA_COLLECTION_CURRENT,
    DRAFTS_DIR,
    PIPELINE_MAX_REPORT_ITEMS,
    REPORTS_DIR,
    USE_SAMPLE_DOCS,
)
from core.retriever import retrieve_relevant_chunks
from utils.file_handler import save_json, save_text, versioned_filename
from utils.logger import get_logger

logger = get_logger("main_pipeline")

MAX_LLM_REPORT_ITEMS = PIPELINE_MAX_REPORT_ITEMS


def _collect_documents(
    direct_urls: Optional[list[str]] = None,
    sample_mode: Optional[bool] = None,
) -> list[dict]:
    if sample_mode is None:
        sample_mode = USE_SAMPLE_DOCS

    if sample_mode:
        docs = get_sample_docs()
        if docs:
            logger.info("Using sample PDFs found in data/raw/")
            return docs
        logger.info("No sample PDFs found; falling back to live scraping")

    if direct_urls:
        logger.info("Downloading direct document URLs")
        return crawl_and_download(urls=direct_urls)

    logger.info("Fetching regulator content via AI scraper")
    docs = fetch_regulator_updates()
    if docs:
        return docs

    logger.info("AI scraper found no usable documents; falling back to RBI crawler")
    return crawl_and_download()


def _build_added_changes_from_chunks(
    chunks: list[dict],
    only_documents: Optional[set[str]] = None,
) -> list[dict]:
    seen: set[tuple[str, str]] = set()
    changes: list[dict] = []

    for chunk in chunks:
        metadata = chunk.get("metadata", {})
        document_name = str(metadata.get("document_name", "unknown"))
        clause_id = str(metadata.get("clause_id", "unknown"))

        if only_documents and document_name not in only_documents:
            continue

        key = (document_name, clause_id)
        if key in seen:
            continue
        seen.add(key)

        changes.append(
            {
                "type": "added",
                "clause_id": clause_id,
                "document_name": document_name,
                "page": metadata.get("page", 0),
                "previous_text": "",
                "current_text": chunk.get("text", ""),
                "similarity": 0.0,
                "llm_analysis": {
                    "has_change": True,
                    "change_type": "policy_addition",
                    "what_changed": "New regulatory content ingested for monitoring.",
                    "before_value": "",
                    "after_value": chunk.get("text", "")[:500],
                    "source_page": metadata.get("page", 0),
                    "source_clause": clause_id,
                    "confidence": 0.8,
                },
            }
        )

    return changes


def _severity_rank(severity: str) -> int:
    return {"HIGH": 0, "MEDIUM": 1, "LOW": 2}.get(str(severity).upper(), 3)


def _safe_generate_ceo_brief(changes: list[dict], impacts: list[dict]) -> str:
    try:
        return generate_ceo_brief(changes, impacts)
    except Exception as exc:
        logger.warning("CEO brief generation failed: %s", exc)
        return "CEO brief generation failed. Review the JSON report for detected changes."


def _safe_generate_policy_update(change: dict, impact: dict) -> str:
    try:
        return generate_policy_update(change, impact)
    except Exception as exc:
        logger.warning(
            "Policy draft generation failed for %s clause %s: %s",
            change.get("document_name"),
            change.get("clause_id"),
            exc,
        )
        return "Policy draft generation failed for this change."


def _safe_validate(text: str, query: str) -> dict:
    try:
        context = retrieve_relevant_chunks(query, CHROMA_COLLECTION_CURRENT)
        return validate_with_context(text, context)
    except Exception as exc:
        logger.warning("Validation failed: %s", exc)
        return {
            "artifact": query,
            "verdict": "SKIPPED",
            "confidence": 0.0,
            "hallucinations_found": [str(exc)],
            "unsupported_claims": [],
            "corrected_claims": {},
        }


def _persist_outputs(
    changes: list[dict],
    impacts: list[dict],
    drafts: list[dict],
    ceo_brief: str,
    compliance_report: str,
    validations: list[dict],
    summary: dict,
) -> dict:
    report_paths: dict[str, str] = {}

    summary_path = REPORTS_DIR / versioned_filename("pipeline_summary", "json")
    save_json(summary, summary_path)
    report_paths["summary_json"] = str(summary_path)

    if changes:
        changes_path = REPORTS_DIR / versioned_filename("changes", "json")
        impacts_path = REPORTS_DIR / versioned_filename("impacts", "json")
        drafts_path = DRAFTS_DIR / versioned_filename("policy_drafts", "json")
        compliance_path = REPORTS_DIR / versioned_filename("compliance_report", "txt")
        ceo_path = REPORTS_DIR / versioned_filename("ceo_brief", "txt")
        validation_path = REPORTS_DIR / versioned_filename("validations", "json")

        save_json(changes, changes_path)
        save_json(impacts, impacts_path)
        save_json(drafts, drafts_path)
        save_text(compliance_report, compliance_path)
        save_text(ceo_brief, ceo_path)
        save_json(validations, validation_path)

        report_paths.update(
            {
                "changes_json": str(changes_path),
                "impacts_json": str(impacts_path),
                "drafts_json": str(drafts_path),
                "compliance_report": str(compliance_path),
                "ceo_brief": str(ceo_path),
                "validations_json": str(validation_path),
            }
        )

    return report_paths


def run_pipeline(
    direct_urls: Optional[list[str]] = None,
    sample_mode: Optional[bool] = None,
) -> dict:
    documents = _collect_documents(direct_urls=direct_urls, sample_mode=sample_mode)
    if not documents:
        logger.warning("No documents available for processing")
        summary = {
            "generated_at": datetime.now().isoformat(),
            "documents_processed": 0,
            "chunks_stored": 0,
            "changes_detected": 0,
            "impacts_mapped": 0,
            "drafts_generated": 0,
            "validations_run": 0,
            "new_documents_in_cycle": 0,
            "new_document_titles": [],
            "message": "No documents were available to process.",
        }
        summary["artifacts"] = _persist_outputs([], [], [], "", "", [], summary)
        return summary

    all_chunks: list[dict] = []
    processed_documents: list[dict] = []
    new_document_titles: set[str] = set()

    for document in documents:
        pdf_path = document.get("path")
        title = document.get("title") or Path(str(pdf_path)).stem
        pages = extract_text_by_page(pdf_path)
        if not pages:
            logger.warning("Skipping %s because no text was extracted", title)
            continue

        full_text = "\n\n".join(page["text"] for page in pages)
        cleaned_text = clean_rbi_text(full_text)
        clauses = split_into_clauses(cleaned_text, document_name=title)

        if clauses:
            chunks = chunker.chunk_clauses(clauses)
            logger.info("Document '%s' produced %d clauses", title, len(clauses))
        else:
            chunks = chunker.chunk_raw_pages(pages, title)
            logger.info("Document '%s' fell back to page-level chunking", title)

        all_chunks.extend(chunks)
        processed_documents.append(
            {
                "title": title,
                "path": str(pdf_path),
                "clauses": len(clauses),
                "chunks": len(chunks),
                "is_new": bool(document.get("is_new", False)),
                "source": document.get("source") or document.get("category") or "unknown",
                "url": document.get("url", ""),
            }
        )
        if document.get("is_new", False):
            new_document_titles.add(title)

    if not all_chunks:
        logger.warning("No chunks were created from the collected documents")
        summary = {
            "generated_at": datetime.now().isoformat(),
            "documents_processed": len(processed_documents),
            "chunks_stored": 0,
            "changes_detected": 0,
            "impacts_mapped": 0,
            "drafts_generated": 0,
            "validations_run": 0,
            "new_documents_in_cycle": len(new_document_titles),
            "new_document_titles": sorted(new_document_titles),
            "documents": processed_documents,
            "message": "Documents were collected but no chunks were created.",
        }
        summary["artifacts"] = _persist_outputs([], [], [], "", "", [], summary)
        return summary

    stored_count = embedder.embed_and_store(all_chunks, rotate=True)

    changes = diff_engine.find_changed_clauses()
    if not changes and new_document_titles:
        changes = _build_added_changes_from_chunks(all_chunks, new_document_titles)
        if changes:
            logger.info(
                "No semantic diff detected, but %d clause-level additions were synthesized from %d new documents",
                len(changes),
                len(new_document_titles),
            )

    if not changes:
        logger.info("No clause-level changes detected.")
        summary = {
            "generated_at": datetime.now().isoformat(),
            "documents_processed": len(processed_documents),
            "chunks_stored": stored_count,
            "changes_detected": 0,
            "impacts_mapped": 0,
            "drafts_generated": 0,
            "validations_run": 0,
            "new_documents_in_cycle": len(new_document_titles),
            "new_document_titles": sorted(new_document_titles),
            "documents": processed_documents,
            "message": "No clause-level changes detected.",
        }
        summary["artifacts"] = _persist_outputs([], [], [], "", "", [], summary)
        return summary

    impacts = [map_change_to_impact(change) for change in changes]
    ranked = sorted(
        zip(changes, impacts),
        key=lambda item: (_severity_rank(item[1].get("severity")), item[0].get("document_name", "")),
    )
    report_pairs = ranked[:MAX_LLM_REPORT_ITEMS]
    report_changes = [item[0] for item in report_pairs]
    report_impacts = [item[1] for item in report_pairs]

    drafts = []
    for change, impact in report_pairs:
        drafts.append(
            {
                "document_name": change.get("document_name"),
                "clause_id": change.get("clause_id"),
                "memo": _safe_generate_policy_update(change, impact),
            }
        )

    ceo_brief = _safe_generate_ceo_brief(report_changes, report_impacts)
    compliance_report = generate_compliance_report(report_changes, report_impacts, drafts)

    validations = []
    if ceo_brief:
        verdict = _safe_validate(ceo_brief, "latest regulatory changes summary")
        verdict["artifact"] = "ceo_brief"
        validations.append(verdict)
    if compliance_report:
        verdict = _safe_validate(compliance_report, "supporting clauses for compliance report")
        verdict["artifact"] = "compliance_report"
        validations.append(verdict)

    summary = {
        "generated_at": datetime.now().isoformat(),
        "documents_processed": len(processed_documents),
        "chunks_stored": stored_count,
        "changes_detected": len(changes),
        "impacts_mapped": len(impacts),
        "drafts_generated": len(drafts),
        "validations_run": len(validations),
        "new_documents_in_cycle": len(new_document_titles),
        "new_document_titles": sorted(new_document_titles),
        "documents": processed_documents,
        "report_subset_size": len(report_changes),
        "message": "Pipeline completed successfully.",
    }
    summary["artifacts"] = _persist_outputs(
        changes,
        impacts,
        drafts,
        ceo_brief,
        compliance_report,
        validations,
        summary,
    )
    return summary


def _print_summary(summary: dict) -> None:
    print("=== Pipeline Summary ===")
    print(f"Documents processed: {summary.get('documents_processed', 0)}")
    print(f"Chunks stored:      {summary.get('chunks_stored', 0)}")
    print(f"Changes detected:   {summary.get('changes_detected', 0)}")
    print(f"Impacts mapped:     {summary.get('impacts_mapped', 0)}")
    print(f"Drafts generated:   {summary.get('drafts_generated', 0)}")
    print(f"Validations run:    {summary.get('validations_run', 0)}")
    artifacts = summary.get("artifacts", {})
    if artifacts.get("summary_json"):
        print(f"Summary JSON:       {artifacts['summary_json']}")


if __name__ == "__main__":
    logger.info("Pipeline invoked as script")
    summary = run_pipeline(sample_mode=None)
    _print_summary(summary)
    logger.info("Pipeline summary printed to console")
