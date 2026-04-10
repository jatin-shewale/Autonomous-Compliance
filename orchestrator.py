import os
import sys
import time
import argparse
from datetime import datetime

# Force UTF-8 stdout so Unicode chars (em-dash, rupee sign, etc.) print on
# any Windows console codepage. Must happen before any print() call.
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import schedule
from bs4 import BeautifulSoup

from config import (
    CHROMA_PERSIST_DIR,
    SCRAPE_INTERVAL_MINUTES,
    REPORTS_DIR,
    EMBEDDING_MODEL,
    DB_PATH,
)
from scrapers import RBIScraper, SEBIScraper, MCAScraper
from agents import PDFExtractor, DiffAgent, ImpactMapper, DraftAgent, ReportAgent
from db import CircularTracker, ComplianceVectorStore


class Orchestrator:
    def __init__(self, dry_run: bool = False) -> None:
        self.dry_run = dry_run

        # Persistent storage
        self.tracker = CircularTracker(DB_PATH)
        self.vector_store = ComplianceVectorStore(
            persist_dir=CHROMA_PERSIST_DIR,
            embedding_model=EMBEDDING_MODEL,
        )

        # Agents that are always needed
        self.extractor = PDFExtractor()
        self.report_agent = ReportAgent()

        # LLM-backed agents — skip in dry-run to avoid Ollama dependency
        if not dry_run:
            self.diff_agent = DiffAgent()
            self.impact_mapper = ImpactMapper(self.vector_store)
            self.draft_agent = DraftAgent()

        # Scrapers: list of (label, scraper_instance) tuples
        self.scrapers = [
            ("RBI", RBIScraper()),
            ("SEBI", SEBIScraper()),
            ("MCA", MCAScraper()),
        ]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _log(self, msg: str) -> None:
        """Print *msg* prefixed with a formatted UTC-local timestamp."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{ts}] {msg}")

    # ------------------------------------------------------------------
    # Core pipeline
    # ------------------------------------------------------------------

    def run_pipeline(self) -> None:
        label = " (DRY RUN)" if self.dry_run else ""
        self._log(f"Starting compliance pipeline{label}.")

        os.makedirs(REPORTS_DIR, exist_ok=True)

        # ----------------------------------------------------------------
        # Step 1: Scrape all sources
        # ----------------------------------------------------------------
        all_circulars: list[dict] = []
        for name, scraper in self.scrapers:
            try:
                circulars = scraper.scrape_circulars()
                self._log(f"[{name}] Scraped {len(circulars)} circular(s).")
                all_circulars.extend(circulars)
            except Exception as exc:
                self._log(f"[{name}] Scrape failed: {exc}")

        # ----------------------------------------------------------------
        # Step 2: Filter to new-only circulars
        # ----------------------------------------------------------------
        new_circulars: list[dict] = []
        for circular in all_circulars:
            circular_id = circular.get("id", "")
            if not circular_id:
                continue
            if self.tracker.is_new(circular_id):
                self.tracker.mark_seen(
                    circular_id=circular_id,
                    source=circular.get("source", ""),
                    subject=circular.get("title", ""),
                    date_published=circular.get("date", ""),
                )
                new_circulars.append(circular)

        self._log(
            f"New circulars: {len(new_circulars)} of {len(all_circulars)} total."
        )

        # ----------------------------------------------------------------
        # Step 3: Process each new circular
        # ----------------------------------------------------------------
        for circular in new_circulars:
            circular_id = circular.get("id", "")
            title = circular.get("title", circular_id)
            source = circular.get("source", "")
            detail_url = circular.get("detail_url", "")

            self._log(f"Processing [{source}] {circular_id}: {title}")

            # ---- 3a: Collect PDF links ----
            pdf_links: list[str] = list(circular.get("pdf_links") or [])

            if not pdf_links and detail_url:
                # Fetch PDF links from the detail page via the matching scraper
                try:
                    scraper_obj = self._scraper_for(source)
                    if scraper_obj is not None:
                        pdf_links = scraper_obj.get_pdf_links(detail_url)
                        self._log(
                            f"  Found {len(pdf_links)} PDF link(s) from detail page."
                        )
                except Exception as exc:
                    self._log(f"  Could not fetch PDF links: {exc}")

            # ---- 3b: Download and extract text from PDFs ----
            text = ""
            for pdf_url in pdf_links:
                try:
                    extracted = self.extractor.download_and_extract(pdf_url)
                    if extracted:
                        text += extracted + "\n"
                except Exception as exc:
                    self._log(f"  PDF extraction failed for {pdf_url}: {exc}")
                time.sleep(1)

            # ---- 3c: Fallback — scrape visible text from detail page ----
            if not text.strip() and detail_url:
                try:
                    scraper_obj = self._scraper_for(source)
                    if scraper_obj is not None and hasattr(scraper_obj, "get_detail_page"):
                        html = scraper_obj.get_detail_page(detail_url)
                        if html:
                            soup = BeautifulSoup(html, "html.parser")
                            text = soup.get_text(separator="\n", strip=True)
                            self._log(
                                f"  Fallback HTML text extracted ({len(text)} chars)."
                            )
                except Exception as exc:
                    self._log(f"  Fallback detail-page fetch failed: {exc}")

            # ---- 3d: Skip if still no text ----
            if not text.strip():
                self._log(f"  No text extracted — skipping {circular_id}.")
                continue

            # ---- 3e: Dry-run short-circuit ----
            if self.dry_run:
                self._log(
                    f"  [DRY RUN] Extracted {len(text)} char(s) — skipping analysis."
                )
                continue

            # ---- 3f: Find previous version from vector store ----
            previous_text = ""
            try:
                previous_text = self.vector_store.find_previous_version(circular_id)
            except Exception as exc:
                self._log(f"  Could not retrieve previous version: {exc}")

            # ---- 3g: Compute diff ----
            diffs: list[dict] = []
            try:
                diffs = self.diff_agent.compute_diff(previous_text, text)
                self._log(f"  {len(diffs)} diff(s) computed.")
            except Exception as exc:
                self._log(f"  Diff computation failed: {exc}")

            # ---- 3h: Store new version in vector store ----
            try:
                self.vector_store.ingest_regulation(
                    text=text,
                    metadata={
                        "circular_ref": circular_id,
                        "source": source,
                        "date": circular.get("date", ""),
                        "subject": title,
                    },
                )
            except Exception as exc:
                self._log(f"  Vector store ingestion failed: {exc}")

            # ---- 3i: Map impacts ----
            impacts: list[dict] = []
            try:
                # Enrich each diff with regulation context for the mapper
                enriched_diffs = [
                    {
                        **diff,
                        "title": title,
                        "source": source,
                        "date_published": circular.get("date", ""),
                    }
                    for diff in diffs
                ]
                impacts = self.impact_mapper.map_impacts(enriched_diffs)
                self._log(f"  {len(impacts)} impact(s) mapped.")
            except Exception as exc:
                self._log(f"  Impact mapping failed: {exc}")

            # ---- 3j: Draft amendments for critical/moderate impacts ----
            drafts: list[dict] = []
            for impact in impacts:
                if impact.get("impact_level") not in ("critical", "moderate"):
                    continue
                try:
                    doc_meta = impact.get("document", {})
                    doc_name = (
                        doc_meta.get("name", str(doc_meta))
                        if isinstance(doc_meta, dict)
                        else str(doc_meta)
                    )
                    affected_sections = impact.get("affected_sections", [])
                    section_text = (
                        affected_sections[0] if affected_sections else title
                    )
                    amendment_text = self.draft_agent.generate_amendment(
                        change=impact.get("change", {}),
                        section_text=section_text,
                        doc_name=doc_name,
                    )
                    drafts.append(
                        {
                            "document": doc_name,
                            "section": section_text,
                            "amendment": amendment_text,
                            "urgency": impact.get("deadline_urgency", "next_review"),
                            "required_action": impact.get("required_action", ""),
                        }
                    )
                except Exception as exc:
                    self._log(f"  Draft generation failed: {exc}")

            self._log(f"  {len(drafts)} draft amendment(s) generated.")

            # ---- 3k: Compile and save report ----
            report_path = ""
            try:
                regulation_meta = {
                    "id": circular_id,
                    "title": title,
                    "date": circular.get("date", ""),
                    "url": detail_url,
                    "source": source,
                }
                report = self.report_agent.compile(
                    regulation=regulation_meta,
                    diffs=diffs,
                    impacts=impacts,
                    drafts=drafts,
                )
                # Derive a filesystem path hint from the report's own filenames
                safe_id = circular_id.replace("/", "_").replace("\\", "_")[:60]
                report_path = os.path.join(REPORTS_DIR, f"report_{safe_id}")
                self._log(f"  Report compiled: {report_path}")
            except Exception as exc:
                self._log(f"  Report compilation failed: {exc}")

            # ---- 3l: Mark as processed in tracker ----
            try:
                self.tracker.mark_processed(circular_id, report_path)
            except Exception as exc:
                self._log(f"  Could not mark circular as processed: {exc}")

        self._log("Pipeline run complete.")

    # ------------------------------------------------------------------
    # Scheduler entry point
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Run the pipeline immediately, then on a recurring schedule."""
        self.run_pipeline()

        schedule.every(SCRAPE_INTERVAL_MINUTES).minutes.do(self.run_pipeline)
        self._log(
            f"Scheduler active — next run in {SCRAPE_INTERVAL_MINUTES} minute(s). "
            "Press Ctrl+C to stop."
        )

        try:
            while True:
                schedule.run_pending()
                time.sleep(60)
        except KeyboardInterrupt:
            self._log("Scheduler stopped by user.")

    # ------------------------------------------------------------------
    # Internal utility
    # ------------------------------------------------------------------

    def _scraper_for(self, source: str):
        """Return the scraper instance whose label matches *source*, or None."""
        for name, scraper in self.scrapers:
            if name.upper() == source.upper():
                return scraper
        return None


# ----------------------------------------------------------------------
# CLI entry point
# ----------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Autonomous Compliance Orchestrator",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scrape and extract text only; skip LLM analysis and report generation.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run the pipeline exactly once and exit (no scheduler).",
    )
    args = parser.parse_args()

    orchestrator = Orchestrator(dry_run=args.dry_run)

    if args.once or args.dry_run:
        orchestrator.run_pipeline()
    else:
        orchestrator.start()
