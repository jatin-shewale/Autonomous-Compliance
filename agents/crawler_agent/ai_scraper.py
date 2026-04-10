"""
AI Scraper — Multiregulator document collector
──────────────────────────────────────────────
Fetches PDFs from RBI, SEBI, MCA and other configured sources,
deduplicates by URL, and downloads them into data/raw/ using the
existing crawler utilities so the downstream pipeline can run
without manual staging.
"""
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from agents.crawler_agent.crawler import HEADERS, download_pdf
from config.constants import REGULATOR_SCRAPER_SOURCES
from utils.logger import get_logger

logger = get_logger("ai_scraper")


def _extract_pdf_links(html: str, base_url: str) -> Iterable[str]:
    soup = BeautifulSoup(html, "html.parser")
    seen = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if ".pdf" not in href.lower():
            continue
        url = urljoin(base_url, href)
        if url in seen:
            continue
        seen.add(url)
        yield url


def fetch_regulator_updates(max_per_source: int = 3) -> list[dict]:
    downloaded = []
    for source in REGULATOR_SCRAPER_SOURCES:
        list_url = source["list_url"]
        logger.info(f"Scraping {source['name']} list: {list_url}")
        try:
            resp = requests.get(list_url, headers=HEADERS, timeout=20)
            resp.raise_for_status()
        except requests.RequestException as exc:
            logger.warning("Unable to reach %s: %s", source["name"], exc)
            continue

        urls = list(_extract_pdf_links(resp.text, list_url))[:max_per_source]
        logger.info("Found %d PDF candidates for %s", len(urls), source["name"])
        for idx, url in enumerate(urls, start=1):
            filename = f"{source['name']}_{idx}_{Path(urlparse(url).path).name}"
            path, is_new = download_pdf(url, filename)
            if path:
                downloaded.append({
                    "path": str(path),
                    "title": Path(path).stem,
                    "url": url,
                    "source": source["name"],
                    "is_new": is_new,
                })
    return downloaded
