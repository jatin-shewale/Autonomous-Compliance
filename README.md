# Autonomous Compliance & Regulatory Intelligence System

A multi-agent Python application that autonomously monitors Indian regulatory bodies (**RBI**, **SEBI**, **MCA**), detects changes in newly published circulars, maps them against internal company documents, drafts amendments, and generates actionable compliance impact reports — all powered by **local LLMs** (Ollama + llama3), with zero dependency on paid APIs.

---

## Highlights

- **100% local** — no OpenAI, no API keys, no data leaving your machine
- **Multi-agent pipeline** — scrapers, extractors, differ, impact mapper, drafter, reporter
- **Three regulators supported** — RBI, SEBI, MCA (with Selenium fallback to TaxGuru)
- **Semantic impact analysis** — ChromaDB vector search matches regulatory changes to your internal policies
- **LLM-powered drafting** — generates formal amendment language for affected documents
- **FastAPI dashboard** — live stats, report browser, manual scan trigger
- **Scheduled runs** — pipeline executes on a configurable cadence via the `schedule` library
- **Idempotent** — SQLite tracker prevents re-processing the same circulars

---

## Architecture

```
                      ┌─────────────────┐
                      │   Orchestrator  │
                      └────────┬────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
   ┌─────────┐            ┌─────────┐            ┌─────────┐
   │  RBI    │            │  SEBI   │            │   MCA   │
   │ Scraper │            │ Scraper │            │ Scraper │
   └────┬────┘            └────┬────┘            └────┬────┘
        └────────────────┬─────┴──────────────────────┘
                         ▼
               ┌──────────────────┐
               │ SQLite Tracker   │──── filters new circulars
               └────────┬─────────┘
                        ▼
               ┌──────────────────┐
               │  PDF Extractor   │──── PyMuPDF
               └────────┬─────────┘
                        ▼
               ┌──────────────────┐
               │   Diff Agent     │──── ChatOllama (llama3)
               └────────┬─────────┘
                        ▼
               ┌──────────────────┐      ┌──────────────────┐
               │   ChromaDB       │◄─────│ Internal Docs    │
               │  (regulations +  │      │   (policies,     │
               │   internal_docs) │      │   contracts,     │
               └────────┬─────────┘      │   products)      │
                        ▼                └──────────────────┘
               ┌──────────────────┐
               │ Impact Mapper    │──── vector search + LLM
               └────────┬─────────┘
                        ▼
               ┌──────────────────┐
               │  Draft Agent     │──── amendment generation
               └────────┬─────────┘
                        ▼
               ┌──────────────────┐
               │ Report Agent     │──── JSON + Markdown
               └────────┬─────────┘
                        ▼
               ┌──────────────────┐
               │  FastAPI UI      │──── http://localhost:8000
               └──────────────────┘
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for a deeper breakdown of every component.

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM | **Ollama + llama3** (local, temperature=0) |
| LLM Framework | **LangChain** + `langchain-ollama` |
| Embeddings | **sentence-transformers/all-mpnet-base-v2** (local HuggingFace) |
| Vector Store | **ChromaDB** (PersistentClient) |
| PDF Extraction | **PyMuPDF** (fitz) |
| Web Scraping | **BeautifulSoup4** + **Selenium** (MCA fallback) |
| Relational DB | **SQLite** (for circular tracking) |
| Scheduling | **schedule** library |
| Web UI | **FastAPI** + **Jinja2** |
| Config | **python-dotenv** |

---

## Project Structure

```
Autonomous-Compliance/
├── scrapers/                    # Web scrapers for each regulator
│   ├── rbi_scraper.py           # RBI circular index (BS_CircularIndexDisplay.aspx)
│   ├── sebi_scraper.py          # SEBI listing (HomeAction.do) with pagination
│   └── mca_scraper.py           # MCA via Selenium, TaxGuru fallback
│
├── agents/                      # Multi-agent pipeline
│   ├── extractor.py             # PDF text extraction (PyMuPDF)
│   ├── differ.py                # LLM-based diff between regulation versions
│   ├── mapper.py                # Impact analysis against internal docs
│   ├── drafter.py               # Formal amendment generation
│   └── reporter.py              # JSON + Markdown report compilation
│
├── db/                          # Persistence layer
│   ├── models.py                # SQLite circular tracker
│   └── vectorstore.py           # ChromaDB + HuggingFace embeddings
│
├── templates/
│   └── dashboard.html           # Jinja2 dashboard UI
│
├── internal_documents/          # Sample company documents (customize this!)
│   ├── policies/
│   │   ├── digital_lending_policy.txt
│   │   └── data_privacy_policy.txt
│   ├── contracts/
│   │   └── loan_agreement_template.txt
│   └── products/
│       └── bnpl_product_spec.txt
│
├── reports/                     # Generated compliance reports (JSON + MD)
│
├── docs/                        # Project documentation
│   └── superpowers/
│       ├── specs/               # Design specs
│       └── plans/               # Implementation plans
│
├── config.py                    # Configuration (env vars)
├── orchestrator.py              # Pipeline orchestrator + scheduler
├── load_internal_docs.py        # Ingest internal docs into ChromaDB
├── app.py                       # FastAPI dashboard server
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
├── README.md                    # You are here
└── ARCHITECTURE.md               # Deeper architecture doc
```

---

## Prerequisites

1. **Python 3.9+**
2. **Ollama** — install from [https://ollama.com/download](https://ollama.com/download)
3. **Chrome / Chromium** (optional, for MCA Selenium scraper — falls back to TaxGuru if missing)
4. **Windows / Linux / macOS** — tested on Windows 11 with Git Bash

---

## Installation

### 1. Clone and enter the project

```bash
git clone <your-repo-url>
cd Autonomous-Compliance
```

### 2. Create a virtual environment

**Windows (Git Bash / PowerShell):**
```bash
python -m venv venv
source venv/Scripts/activate   # Git Bash
# or
venv\Scripts\activate          # PowerShell / cmd
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

> The first install downloads `sentence-transformers` (~420 MB model on first use) and ChromaDB. Allow several minutes.

### 4. Start Ollama and pull llama3

In a **separate terminal** (leave it running):

```bash
ollama serve           # if not already running as a service
ollama pull llama3     # downloads ~4.7 GB
```

Verify:
```bash
ollama list
# should show: llama3:latest
```

### 5. Configure environment

```bash
cp .env.example .env
```

Edit `.env` if you need custom values (defaults are fine for local dev):

```env
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3
CHROMA_PERSIST_DIR=./chroma_db
SCRAPE_INTERVAL_MINUTES=30
EMBEDDING_MODEL=sentence-transformers/all-mpnet-base-v2
```

---

## Usage

The entire system runs from **one command**. Launch the dashboard and drive everything from the UI:

```bash
python app.py
```

Then open **http://localhost:8000** in your browser.

### Dashboard Controls

The dashboard gives you five action buttons:

| Button | What it does |
|---|---|
| **Load Internal Documents** | Ingests everything from `internal_documents/` into ChromaDB — run this first |
| **Run Pipeline (Dry Run)** | Scrapes RBI/SEBI/MCA, downloads PDFs, extracts text — no LLM calls (fast test) |
| **Run Pipeline (Full)** | Complete pipeline: scrape, diff, map impacts, draft amendments, generate reports (requires Ollama) |
| **Reset Tracker DB** | Clears the SQLite tracker so all circulars are treated as new again |
| **Refresh Page** | Reloads stats and tables |

### Live Task Panel

Below the buttons, a dark **Task Panel** shows:
- Current task status (idle / running / completed / failed)
- Elapsed time
- **Live log output** — streams stdout from the running task in real time
- Only one task can run at a time (other buttons disabled while busy)

### System Status Pills

The header shows two status pills:
- **Ollama** — whether the local LLM is online and has the configured model available
- **Docs** — how many internal document chunks are in the ChromaDB vector store

These refresh every 10 seconds.

### Recommended First Run

1. Start Ollama in a separate terminal: `ollama serve` and `ollama pull llama3`
2. Start the dashboard: `python app.py`
3. Open http://localhost:8000
4. Click **Load Internal Documents** — wait for "completed" status
5. Click **Run Pipeline (Dry Run)** — verifies scrapers and PDF extraction work (no LLM)
6. Click **Run Pipeline (Full)** — runs the complete compliance analysis

### Command-Line Mode (Optional)

The old CLI tools still work for automation / scheduled runs:

```bash
python load_internal_docs.py      # ingest internal docs
python orchestrator.py --dry-run  # scrape only, no LLM
python orchestrator.py --once     # run pipeline once
python orchestrator.py            # continuous scheduler (every 30 min)
```

---

## Configuration Reference

All configuration lives in [`config.py`](config.py) and can be overridden via `.env`:

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama HTTP endpoint |
| `OLLAMA_MODEL` | `llama3` | Model name for all LLM calls |
| `CHROMA_PERSIST_DIR` | `./chroma_db` | ChromaDB storage directory |
| `SCRAPE_INTERVAL_MINUTES` | `30` | Pipeline cadence (in continuous mode) |
| `EMBEDDING_MODEL` | `sentence-transformers/all-mpnet-base-v2` | HuggingFace embedding model |
| `REPORTS_DIR` | `./reports` | Output directory for JSON + MD reports |
| `INTERNAL_DOCS_DIR` | `./internal_documents` | Where your policies/contracts/products live |
| `DB_PATH` | `./compliance.db` | SQLite tracker database |

---

## Customizing for Your Organization

### Add your own internal documents

Drop your documents into the appropriate subfolder of `internal_documents/`:

- `internal_documents/policies/` — company policies (`.txt`, `.md`, or `.pdf`)
- `internal_documents/contracts/` — contract templates
- `internal_documents/products/` — product specifications

Then re-run:
```bash
python load_internal_docs.py
```

The loader auto-infers document type from the parent folder (`policies` → `policy`, etc.).

### Add a new scraper

1. Create `scrapers/<new>_scraper.py` with a class exposing:
   - `scrape_circulars() -> list[dict]` — return dicts with keys `id`, `title`, `date`, `detail_url`, `source`, `pdf_links`
   - `get_pdf_links(detail_url) -> list[str]`
   - `get_detail_page(detail_url) -> str`
2. Register it in `scrapers/__init__.py`
3. Add it to the `self.scrapers` list in `orchestrator.py`

### Swap the LLM model

Edit `.env`:
```env
OLLAMA_MODEL=mistral            # or qwen2.5, phi3, llama3.1, etc.
```

Then `ollama pull mistral`. No code changes required — `ChatOllama` picks up the new model name.

---

## How the Pipeline Works

1. **Scrape** — every configured source is polled for new circulars (page 1 only for MVP)
2. **Deduplicate** — SQLite tracker filters out previously-seen circular IDs
3. **Extract** — PDFs are downloaded and text-extracted via PyMuPDF; HTML detail pages are a fallback
4. **Retrieve previous version** — ChromaDB is queried for any prior version of the same circular reference
5. **Compute diff** — `ChatOllama` compares old vs new text and returns a JSON array of changes with severity ratings
6. **Store new version** — the new text is chunked (500-char windows, 50-char overlap) and embedded into the `regulations` collection
7. **Map impacts** — for each change, the top-5 most semantically similar internal documents are fetched from ChromaDB; the LLM assesses each for `is_affected`, `impact_level`, `required_action`, `deadline_urgency`
8. **Draft amendments** — for every critical or moderate impact, the `DraftAgent` generates formal amendment language
9. **Compile report** — the `ReportAgent` produces a structured JSON report with executive summary, impact matrix, priority actions, and a human-readable Markdown version
10. **Mark processed** — the SQLite tracker records the report path and marks the circular as handled

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'fitz'` | `pip install pymupdf` |
| `ConnectionError` when calling Ollama | Ensure `ollama serve` is running and `OLLAMA_HOST` matches |
| `langchain.text_splitter` deprecation warnings | Safe to ignore — the code falls back to `langchain_text_splitters` automatically |
| Empty `scrape_circulars()` result from RBI/SEBI | Government sites occasionally block — check that the User-Agent is not rate-limited, or run via a VPN |
| MCA scraper returns 403 | This is expected. The scraper silently falls back to TaxGuru. |
| Selenium `WebDriverException` | Install Chrome/Chromium, or uninstall Selenium and rely on the TaxGuru fallback |
| ChromaDB error "collection already exists" | Safe — `get_or_create_collection()` handles this idempotently |
| Reports are empty / LLM returns nothing | Check that `ollama run llama3` can produce output; the temperature is 0 so it will be deterministic |

---

## Security & Privacy

- **No data leaves your machine.** Everything runs locally: the LLM (Ollama), embeddings (sentence-transformers), and vector store (ChromaDB).
- **No API keys required** for the core pipeline.
- **`.env` is gitignored** — do not commit secrets.
- **Internal documents stay local** — only their embeddings are stored, in `./chroma_db/`.
- Treat the **`compliance.db`** SQLite file as sensitive — it contains metadata about tracked circulars.

---

## Development

### Running without the scheduler

```bash
python orchestrator.py --once         # one pass, then exit
python orchestrator.py --dry-run      # no LLM calls
```

### Testing the reporter in isolation

See the verification test in the conversation history — you can mock `ImpactMapper` outputs and pass them straight to `ReportAgent.compile()`.

### Logs

All agents log to stdout with source-prefixed tags:
- `[RBI]`, `[SEBI]`, `[MCA]` — scrapers
- `[Extractor]` — PDF extraction
- `[Differ]`, `[ImpactMapper]`, `[Reporter]` — agents
- Orchestrator prepends `[YYYY-MM-DD HH:MM:SS]` timestamps

---

## Roadmap

- [ ] RBI pagination (ASP.NET postback support)
- [ ] Email / Slack notifications on critical-impact detection
- [ ] Report diff view in the dashboard (before/after comparison)
- [ ] Multi-language support for non-English circulars
- [ ] Reuse existing React `Frontend/` as a nicer dashboard
- [ ] Fine-tune a smaller model on compliance text for faster inference

---

## License

This project is intended for internal use by compliance teams. Add your organization's license here before distributing.

---

## Acknowledgments

- **Ollama** — for making local LLM inference trivial
- **ChromaDB** — for a zero-config local vector store
- **LangChain** — for the agent / prompt infrastructure
- **RBI, SEBI, MCA** — for publishing circulars publicly (please don't block our scrapers)
