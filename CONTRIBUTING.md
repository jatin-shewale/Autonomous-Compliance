# Contributing

Thanks for your interest in contributing! This document outlines how to set up your development environment and the conventions we follow.

## Development Setup

1. **Fork and clone the repo**
2. **Create a virtual environment** (see [README.md](README.md#installation))
3. **Install dependencies** — `pip install -r requirements.txt`
4. **Ensure Ollama is running** with `llama3` pulled
5. **Copy `.env.example` to `.env`** and adjust as needed

## Code Conventions

- **Python style** — follow PEP 8; prefer type hints on public methods
- **Docstrings** — document every public class and method with a brief description, parameters, and return value
- **Error handling** — scrapers and LLM calls must be wrapped in `try/except` and log with a source prefix (e.g., `[RBI]`, `[Differ]`)
- **No hardcoded secrets** — all config goes through `config.py` and `.env`
- **One responsibility per file** — if an agent file grows past ~300 lines, consider splitting it
- **Prefer dicts over classes** for inter-module data transfer — keeps interfaces flexible

## Adding a New Scraper

1. Create `scrapers/<name>_scraper.py` with a class that implements:
   - `scrape_circulars() -> list[dict]`
   - `get_detail_page(detail_url) -> str`
   - `get_pdf_links(detail_url) -> list[str]`
2. Return dicts with keys: `id`, `title`, `date`, `detail_url`, `source`, `pdf_links`
3. Register the class in `scrapers/__init__.py`
4. Add it to the `self.scrapers` list in `Orchestrator.__init__`
5. Test with `python orchestrator.py --dry-run`

## Adding a New Agent

1. Create `agents/<name>.py` with a class that follows the `ChatOllama` pattern from `agents/differ.py`
2. Import `OLLAMA_HOST`, `OLLAMA_MODEL` from `config`
3. Use `temperature=0` for deterministic output
4. Strip markdown code fences before JSON parsing
5. Add `time.sleep(1)` between LLM calls to avoid overwhelming Ollama
6. Register in `agents/__init__.py`

## Testing Changes

Before opening a PR:

1. **Smoke-test imports:**
   ```bash
   python -c "from orchestrator import Orchestrator; print('OK')"
   ```

2. **Run dry-run orchestrator** (no LLM calls):
   ```bash
   python orchestrator.py --dry-run
   ```

3. **Run the full pipeline once** (requires Ollama running):
   ```bash
   python orchestrator.py --once
   ```

4. **Start the dashboard** and verify it renders:
   ```bash
   python app.py
   # visit http://localhost:8000
   ```

## Pull Request Checklist

- [ ] Code compiles (`python -m py_compile <files>`)
- [ ] All new modules import cleanly
- [ ] No hardcoded credentials or API keys
- [ ] Error handling in place for network / LLM failures
- [ ] README.md or ARCHITECTURE.md updated if behavior changed
- [ ] `.env.example` updated if new config variables added

## Commit Style

- Use conventional commits where possible: `feat:`, `fix:`, `docs:`, `refactor:`, `chore:`
- Keep commits focused — one logical change per commit
- Reference issues in the commit body when applicable

## Questions

Open a GitHub issue or reach out to the maintainer.
