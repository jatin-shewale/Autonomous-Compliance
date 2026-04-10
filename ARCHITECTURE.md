# Architecture

This document provides a deeper dive into the design, data flow, and component contracts of the Autonomous Compliance & Regulatory Intelligence System.

---

## Design Principles

1. **Local first** — No external API calls. Everything (LLM, embeddings, vector store) runs on-device.
2. **Modular agents** — Each agent has one responsibility with a narrow public interface. Agents are independently testable.
3. **Explicit contracts** — Every inter-module boundary is a plain Python `dict` with documented keys. No ORM, no type magic.
4. **Idempotent pipeline** — The SQLite tracker ensures re-running the pipeline skips already-processed circulars. ChromaDB `upsert` means re-ingesting the same regulation won't duplicate.
5. **Fail-soft** — Each scraper is wrapped in try/except so one failing source doesn't block the others.

---

## High-Level Flow

```
┌──────────────────────────────────────────────────────────┐
│                      Orchestrator                        │
│                                                          │
│  1. Scrape all sources                                   │
│  2. Filter to new circulars (SQLite tracker)             │
│  3. For each new circular:                               │
│     a. Extract PDF text                                  │
│     b. Retrieve previous version from ChromaDB           │
│     c. Compute diff (LLM)                                │
│     d. Store new version in ChromaDB                    │
│     e. Map impacts (vector search + LLM)                 │
│     f. Draft amendments for critical/moderate            │
│     g. Compile JSON + Markdown report                    │
│     h. Mark processed in tracker                         │
└──────────────────────────────────────────────────────────┘
```

---

## Component Contracts

### Scrapers (`scrapers/`)

All three scrapers expose the **same interface** so the orchestrator can treat them interchangeably:

```python
class SomeScraper:
    def scrape_circulars(self) -> list[dict]: ...
    def get_detail_page(self, detail_url: str) -> str: ...
    def get_pdf_links(self, detail_url: str) -> list[str]: ...
```

**Return shape of `scrape_circulars()`:**

```python
{
    "id": "RBI/2025-26/252",          # unique identifier
    "title": "Digital Lending Guidelines Update",
    "date": "27.3.2026",
    "detail_url": "https://rbi.org.in/...",
    "source": "RBI",                    # "RBI" | "SEBI" | "MCA"
    "pdf_links": [],                    # may be populated on-demand
}
```

### PDFExtractor (`agents/extractor.py`)

Pure PDF processing — no LLM calls.

```python
class PDFExtractor:
    def extract_text(self, pdf_path: str) -> str: ...
    def extract_with_metadata(self, pdf_path: str) -> dict: ...
    def download_and_extract(self, url: str) -> str: ...
```

- Uses **PyMuPDF (`fitz`)** for extraction
- Downloads temp files and cleans them up in a `finally` block
- Returns empty string on failure (never raises)

### DiffAgent (`agents/differ.py`)

LLM-backed diff computation using `ChatOllama`.

```python
class DiffAgent:
    def compute_diff(self, old_text: str, new_text: str) -> list[dict]: ...
```

**Output shape (per change):**
```python
{
    "section": "Section 3.1 - KYC Requirements",
    "old_text": "...",                    # empty for "added"
    "new_text": "...",                    # empty for "removed"
    "change_type": "modified",            # "added" | "removed" | "modified"
    "significance": "high",               # "high" | "medium" | "low"
    "summary": "Video KYC now mandatory for loans above Rs. 25,000"
}
```

Empty `old_text` → treated as a brand-new regulation; all provisions returned as `added`.

### ImpactMapper (`agents/mapper.py`)

Combines **semantic search** (ChromaDB) with **LLM assessment** per matched document.

```python
class ImpactMapper:
    def __init__(self, vector_store: ComplianceVectorStore): ...
    def map_impacts(self, changes: list[dict]) -> list[dict]: ...
```

**Process per change:**
1. Extract `change.summary` or `change.new_text` as the query
2. Call `vector_store.find_affected_docs(query, k=5)` → top-5 similar internal doc chunks
3. For each match, ask the LLM: is this document affected? If so, at what level?
4. Filter out `is_affected == False` results

**Output shape (per affected doc):**
```python
{
    "change": { ... },                              # the original diff dict
    "document": {                                    # metadata dict from ChromaDB
        "name": "digital_lending_policy.txt",
        "path": "/abs/path/to/file.txt",
        "type": "policy"
    },
    "impact_level": "critical",                      # critical | moderate | informational
    "affected_sections": ["Section 2.1", "Section 2.4"],
    "required_action": "Update V-KYC threshold from Rs. 50,000 to Rs. 25,000",
    "deadline_urgency": "immediate"                  # immediate | 30_days | 90_days | next_review
}
```

> **Note:** `impact.document` is a **metadata dict**, not a string. The `ReportAgent` and `Orchestrator` both handle this correctly.

### DraftAgent (`agents/drafter.py`)

Generates formal policy amendment language.

```python
class DraftAgent:
    def generate_amendment(
        self,
        change: dict,
        section_text: str,
        doc_name: str,
    ) -> str: ...
```

Output is a **formatted string** containing:
1. Document name and section reference
2. Current language (what exists now)
3. Proposed new language (the amendment)
4. Regulatory reference (which circular drove this)
5. Implementation deadline
6. Approval authority

### ReportAgent (`agents/reporter.py`)

Compiles everything into a structured report and saves both JSON and Markdown files.

```python
class ReportAgent:
    def compile(
        self,
        regulation: dict,
        diffs: list,
        impacts: list,
        drafts: list,
    ) -> dict: ...
```

**Output JSON structure:**
```json
{
  "title": "Compliance Impact Report — <subject>",
  "generated_at": "2026-04-10T12:34:56+00:00",
  "source": "RBI",
  "regulation": {
    "id": "RBI/2025-26/252",
    "title": "Digital Lending Update",
    "date": "27.3.2026",
    "url": "https://..."
  },
  "executive_summary": {
    "total_changes": 5,
    "critical_impacts": 2,
    "moderate_impacts": 1,
    "documents_affected": ["digital_lending_policy.txt", "bnpl_product_spec.txt"]
  },
  "changes": [...],
  "impact_matrix": [...],
  "draft_amendments": [...],
  "priority_actions": [...]
}
```

**Filenames:**
- `reports/report_<safe_id>_<YYYYMMDD_HHMMSS>.json`
- `reports/report_<safe_id>_<YYYYMMDD_HHMMSS>.md`

---

## Database Layer

### CircularTracker (`db/models.py`)

Simple SQLite wrapper tracking which circulars have been seen and processed.

**Schema:**
```sql
CREATE TABLE seen_circulars (
    id              TEXT PRIMARY KEY,
    source          TEXT,
    subject         TEXT,
    date_scraped    TEXT,
    date_published  TEXT,
    processed       INTEGER DEFAULT 0,
    report_path     TEXT
);
```

**Methods:**
- `is_new(id) -> bool`
- `mark_seen(id, source, subject, date_published="")`
- `mark_processed(id, report_path)`
- `get_unprocessed() -> list[dict]`
- `get_all() -> list[dict]`
- `get_stats() -> {total, processed, by_source}`

### ComplianceVectorStore (`db/vectorstore.py`)

ChromaDB wrapper with two collections and local embedding.

**Two collections:**
- `regulations` — chunked regulatory text (stored on every pipeline run)
- `internal_docs` — chunked internal company documents (loaded once via `load_internal_docs.py`)

**Embedding model:** `sentence-transformers/all-mpnet-base-v2` via `HuggingFaceEmbeddings`

**Chunking:** `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)`

**Metadata schemas:**

```python
# regulations
{
    "circular_ref": "RBI/2025-26/252",
    "source": "RBI",
    "date": "27.3.2026",
    "subject": "Digital Lending Update"
}

# internal_docs
{
    "name": "digital_lending_policy.txt",
    "path": "/abs/path",
    "type": "policy"   # "policy" | "contract" | "product"
}
```

**Key methods:**
- `ingest_regulation(text, metadata)` — chunk + upsert to `regulations`
- `ingest_internal_doc(text, metadata)` — chunk + upsert to `internal_docs`
- `find_previous_version(circular_ref) -> str` — retrieve prior version text
- `find_affected_docs(change_text, k=10) -> list[dict]` — similarity search

---

## Orchestration (`orchestrator.py`)

### Class `Orchestrator`

```python
class Orchestrator:
    def __init__(self, dry_run: bool = False): ...
    def run_pipeline(self): ...
    def start(self): ...                    # schedules every SCRAPE_INTERVAL_MINUTES
    def _scraper_for(self, source: str): ...
```

**Dry-run mode** (`--dry-run` flag):
- Scrapers run normally
- PDFs are downloaded and text extracted
- **LLM agents are NOT instantiated** — saves time when you just want to validate scrapers
- Reports are not compiled

**CLI flags:**
- `--dry-run` — scrape + extract only, no LLM
- `--once` — run once and exit (no scheduler loop)
- (default) — run immediately, then every `SCRAPE_INTERVAL_MINUTES` minutes

---

## FastAPI Dashboard (`app.py`)

### Routes

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Renders dashboard HTML (stats, circulars, reports) |
| `GET` | `/reports` | JSON list of all reports (summary) |
| `GET` | `/reports/{filename}` | Full JSON of a specific report |
| `POST` | `/scan` | Triggers `Orchestrator.run_pipeline()` in a background thread |
| `GET` | `/api/stats` | JSON stats: totals, critical/moderate counts, by-source breakdown |

### Dashboard Features

- **Stats grid** — total circulars, per-source counts (RBI/SEBI/MCA), reports generated, processed count
- **Recent Circulars table** — last 50 tracked, with source badges and status
- **Recent Reports table** — last 20, with critical-impact badges
- **Run Scan button** — fires a POST to `/scan`, pipeline runs in background, page reloads
- **Inline CSS** — no external assets, fully self-contained

### Lazy Orchestrator Import

`app.py` imports `Orchestrator` **inside the scan handler** to avoid circular imports at module load time:

```python
def run_scan():
    from orchestrator import Orchestrator
    Orchestrator().run_pipeline()
```

---

## LLM Prompt Engineering

All agents use **`temperature=0`** for deterministic, reproducible outputs.

### DiffAgent prompt contract

The system prompt instructs the LLM to return **ONLY a JSON array** — no prose, no markdown fences. The agent still strips fences defensively via regex in case the model ignores instructions.

### ImpactMapper prompt contract

Similar — **ONLY a JSON object** with strict fields. Parse failures return `{"is_affected": False}` to safely skip that document.

### DraftAgent prompt contract

Returns free-form formal policy language (no JSON parsing needed).

---

## Running Order Dependencies

```
config.py
   ├── .env (via python-dotenv)
   └── exports: OLLAMA_HOST, OLLAMA_MODEL, CHROMA_PERSIST_DIR, ...

db/models.py           ← depends on: sqlite3 (stdlib)
db/vectorstore.py      ← depends on: chromadb, langchain_community, langchain_text_splitters

scrapers/*.py          ← depends on: requests, beautifulsoup4, (selenium - optional)

agents/extractor.py    ← depends on: fitz (PyMuPDF), requests
agents/differ.py       ← depends on: langchain_ollama, config
agents/drafter.py      ← depends on: langchain_ollama, config
agents/mapper.py       ← depends on: langchain_ollama, db/vectorstore, config
agents/reporter.py     ← depends on: config

load_internal_docs.py  ← depends on: agents/extractor, db/vectorstore, config
orchestrator.py        ← depends on: ALL scrapers, ALL agents, ALL db modules, config
app.py                 ← depends on: db/models, config, (orchestrator lazily)
```

---

## Extension Points

### Adding a new regulator

1. Create `scrapers/<regulator>_scraper.py` with the three standard methods
2. Add it to `scrapers/__init__.py`
3. Add it to the `Orchestrator.__init__` scraper list

### Swapping the vector store

Replace `ComplianceVectorStore` with your preferred wrapper (e.g., Qdrant, Weaviate, FAISS). Keep the same four public methods (`ingest_regulation`, `ingest_internal_doc`, `find_previous_version`, `find_affected_docs`) and nothing else needs to change.

### Swapping the LLM backend

Change `ChatOllama(...)` in `differ.py`, `mapper.py`, `drafter.py` to any LangChain-compatible LLM:
- `ChatHuggingFace` (local HuggingFace Transformers)
- `LlamaCpp` (direct GGUF loading)
- `ChatOpenAI` (if you ever want to go back)

The rest of the code is model-agnostic.

### Replacing the FastAPI dashboard with React

The existing `Frontend/` directory contains a React + Vite frontend from the earlier version. You can wire it up by:
1. Adding CORS middleware to `app.py`
2. Exposing JSON endpoints (already done — see `/api/stats`, `/reports`)
3. Pointing the React app's API base URL to `http://localhost:8000`

---

## Known Limitations

1. **RBI pagination** — ASP.NET postback is complex; MVP only scrapes page 1 (latest ~20 circulars)
2. **MCA blocks direct requests** — Selenium or TaxGuru fallback is required
3. **LLM token limits** — text is truncated to 3000 chars for diffs and 1500 chars for impact mapping; very long circulars may miss context
4. **No retries on LLM failures** — a single failed Ollama call loses that change/impact
5. **No embeddings cache** — re-ingesting the same regulation recomputes embeddings (though `upsert` prevents duplicate rows)
6. **Single-threaded** — the pipeline processes circulars sequentially

---

## Performance Notes

- **Embedding model load** — ~3-5 seconds on first instantiation
- **Scraping** — ~3-5 seconds per source (rate-limited to 1 req/sec)
- **PDF extraction** — ~0.5-1 second per PDF
- **LLM diff call** — ~10-30 seconds depending on text length and model
- **Impact mapping** — 5 LLM calls per change × 1 second sleep = ~30-60 seconds per change
- **Total pipeline time for 1 new circular with 5 changes** — ~3-5 minutes

Scale considerations:
- For high-volume use, consider batching LLM calls (Ollama supports parallel requests)
- Cache embeddings outside ChromaDB if re-ingestion becomes hot
- Use a larger Ollama model (`llama3:70b`) for higher-quality diffs on critical regulations
