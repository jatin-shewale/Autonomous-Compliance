import os
import sys
import json

# Force UTF-8 stdout for Windows console compatibility (cp932, cp1252, etc.)
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from config import REPORTS_DIR, DB_PATH, CHROMA_PERSIST_DIR
from db.models import CircularTracker
from task_manager import task_manager

app = FastAPI(title="Regulatory Intelligence Dashboard")

# Disable template cache to work around a Python 3.14 + Jinja2 incompatibility
# where the LRUCache internals trip over unhashable weakref-based keys.
# Also enables live template edits without restart.
templates = Jinja2Templates(directory="templates")
templates.env.cache = None
templates.env.auto_reload = True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_tracker() -> CircularTracker:
    """Return a fresh CircularTracker bound to the configured DB path."""
    return CircularTracker(DB_PATH)


def get_reports() -> list[dict]:
    """Return all JSON reports from REPORTS_DIR, sorted by filename descending.

    Each entry is the parsed JSON content of the file with an extra
    ``_filename`` key containing the bare filename (no directory prefix).
    """
    reports: list[dict] = []

    if not os.path.isdir(REPORTS_DIR):
        return reports

    filenames = sorted(
        [f for f in os.listdir(REPORTS_DIR) if f.endswith(".json")],
        reverse=True,
    )

    for filename in filenames:
        filepath = os.path.join(REPORTS_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as fh:
                data: dict = json.load(fh)
            data["_filename"] = filename
            reports.append(data)
        except (json.JSONDecodeError, OSError):
            # Skip files that cannot be read or parsed
            continue

    return reports


# ---------------------------------------------------------------------------
# Page routes
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Render the main compliance dashboard."""
    tracker = get_tracker()
    stats = tracker.get_stats()
    circulars = tracker.get_all()[:50]
    reports = get_reports()
    reports_count = len(reports)

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "stats": stats,
            "circulars": circulars,
            "reports": reports[:20],
            "reports_count": reports_count,
        },
    )


# ---------------------------------------------------------------------------
# Report routes
# ---------------------------------------------------------------------------

@app.get("/reports", response_class=JSONResponse)
async def list_reports():
    """Return a summary list of all available reports."""
    all_reports = get_reports()
    summary = [
        {
            "filename": r.get("_filename", ""),
            "title": r.get("title", ""),
            "generated_at": r.get("generated_at", ""),
            "source": r.get("source", ""),
        }
        for r in all_reports
    ]
    return JSONResponse(content=summary)


@app.get("/reports/{filename}", response_class=JSONResponse)
async def get_report(filename: str):
    """Serve the full JSON for a single report by filename."""
    filepath = os.path.join(REPORTS_DIR, filename)

    if not os.path.isfile(filepath):
        return JSONResponse(
            content={"detail": f"Report '{filename}' not found."},
            status_code=404,
        )

    try:
        with open(filepath, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        return JSONResponse(
            content={"detail": f"Could not read report: {exc}"},
            status_code=500,
        )

    return JSONResponse(content=data)


# ---------------------------------------------------------------------------
# Task action routes (all dispatch via task_manager)
# ---------------------------------------------------------------------------

def _require_idle() -> JSONResponse | None:
    """Return a 409 response if another task is already running, else None."""
    if task_manager.is_running():
        return JSONResponse(
            content={
                "ok": False,
                "message": "Another task is already running. Wait for it to finish.",
            },
            status_code=409,
        )
    return None


@app.post("/load-docs", response_class=JSONResponse)
async def trigger_load_docs():
    """Ingest internal documents from INTERNAL_DOCS_DIR into ChromaDB."""
    busy = _require_idle()
    if busy is not None:
        return busy

    def _run() -> str:
        from load_internal_docs import load_documents
        load_documents()
        return "Internal documents loaded into ChromaDB."

    result = task_manager.start("Load Internal Documents", _run)
    return JSONResponse(content=result)


@app.post("/scan", response_class=JSONResponse)
async def trigger_scan():
    """Run the full compliance pipeline (scrape + LLM + report)."""
    busy = _require_idle()
    if busy is not None:
        return busy

    def _run() -> str:
        from orchestrator import Orchestrator
        orch = Orchestrator(dry_run=False)
        orch.run_pipeline()
        return "Full pipeline completed."

    result = task_manager.start("Run Pipeline (Full)", _run)
    return JSONResponse(content=result)


@app.post("/scan/dry-run", response_class=JSONResponse)
async def trigger_dry_run():
    """Run the pipeline in dry-run mode (scrape + extract, no LLM)."""
    busy = _require_idle()
    if busy is not None:
        return busy

    def _run() -> str:
        from orchestrator import Orchestrator
        orch = Orchestrator(dry_run=True)
        orch.run_pipeline()
        return "Dry-run pipeline completed."

    result = task_manager.start("Run Pipeline (Dry Run)", _run)
    return JSONResponse(content=result)


@app.post("/reset-db", response_class=JSONResponse)
async def trigger_reset_db():
    """Delete the SQLite tracker DB so all circulars are treated as new again."""
    busy = _require_idle()
    if busy is not None:
        return busy

    def _run() -> str:
        if os.path.exists(DB_PATH):
            try:
                os.remove(DB_PATH)
                print(f"[Reset] Deleted tracker DB at {DB_PATH}")
            except Exception as e:
                raise RuntimeError(f"Could not delete tracker DB: {e}")
        else:
            print(f"[Reset] No tracker DB at {DB_PATH} — nothing to delete.")

        # Re-initialise an empty tracker so subsequent queries don't fail
        CircularTracker(DB_PATH)
        return "Tracker DB reset. All circulars will be treated as new."

    result = task_manager.start("Reset Tracker DB", _run)
    return JSONResponse(content=result)


# ---------------------------------------------------------------------------
# Status / stats API
# ---------------------------------------------------------------------------

@app.get("/api/task-status", response_class=JSONResponse)
async def api_task_status():
    """Return the current background task status (polled by the UI)."""
    return JSONResponse(content=task_manager.get_status())


@app.get("/api/stats", response_class=JSONResponse)
async def api_stats():
    """Return aggregate statistics combining DB tracker data with report metrics."""
    tracker = get_tracker()
    db_stats = tracker.get_stats()

    all_reports = get_reports()
    total_reports = len(all_reports)

    critical_impacts = 0
    moderate_impacts = 0
    for report in all_reports:
        exec_summary = report.get("executive_summary", {})
        critical_impacts += exec_summary.get("critical_impacts", 0)
        moderate_impacts += exec_summary.get("moderate_impacts", 0)

    return JSONResponse(
        content={
            "total_circulars": db_stats.get("total", 0),
            "processed": db_stats.get("processed", 0),
            "by_source": db_stats.get("by_source", {}),
            "total_reports": total_reports,
            "critical_impacts": critical_impacts,
            "moderate_impacts": moderate_impacts,
        }
    )


@app.get("/api/system-info", response_class=JSONResponse)
async def api_system_info():
    """Lightweight system health snapshot for the dashboard."""
    info = {
        "chroma_persist_dir": CHROMA_PERSIST_DIR,
        "chroma_exists": os.path.isdir(CHROMA_PERSIST_DIR),
        "db_path": DB_PATH,
        "db_exists": os.path.exists(DB_PATH),
        "reports_dir": REPORTS_DIR,
        "internal_docs_loaded": _count_internal_docs(),
    }

    # Try to ping Ollama (non-blocking check)
    try:
        import requests
        from config import OLLAMA_HOST, OLLAMA_MODEL
        resp = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=2)
        if resp.status_code == 200:
            models = [m.get("name", "") for m in resp.json().get("models", [])]
            info["ollama_status"] = "online"
            info["ollama_model_available"] = any(
                OLLAMA_MODEL in m for m in models
            )
            info["ollama_models"] = models
        else:
            info["ollama_status"] = f"error {resp.status_code}"
            info["ollama_model_available"] = False
    except Exception:
        info["ollama_status"] = "offline"
        info["ollama_model_available"] = False

    return JSONResponse(content=info)


def _count_internal_docs() -> int:
    """Count how many chunks are currently stored in ChromaDB's internal_docs collection."""
    try:
        import chromadb
        client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        coll = client.get_or_create_collection("internal_docs")
        return coll.count()
    except Exception:
        return 0


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("Regulatory Intelligence Dashboard")
    print("=" * 60)
    print(f"Starting server at http://localhost:8000")
    print(f"Open this URL in your browser to access the dashboard.")
    print("Press Ctrl+C to stop.")
    print("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
