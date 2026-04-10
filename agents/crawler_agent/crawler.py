"""
Crawler Agent
─────────────
Scrapes RBI website for new circulars/notifications.
Downloads PDFs to data/raw/.
Detects if a document is new (by hash comparison).
"""
import re
import time
import hashlib
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from config.settings import RAW_DIR
from utils.logger import get_logger
from utils.file_handler import load_json, save_json

logger = get_logger("crawler_agent")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# Track downloaded file hashes to detect changes
HASH_STORE_PATH = RAW_DIR / "downloaded_hashes.json"


def _load_hashes() -> dict:
    return load_json(HASH_STORE_PATH) or {}


def _save_hashes(hashes: dict) -> None:
    save_json(hashes, HASH_STORE_PATH)


def _sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scrape_rbi_notifications(base_url: str = "https://www.rbi.org.in") -> list[dict]:
    """
    Scrape RBI notifications page and return list of circular metadata.
    Returns: [{title, url, date, category}]
    """
    notifications_url = f"{base_url}/Scripts/NotificationUser.aspx"
    logger.info(f"Crawling: {notifications_url}")

    try:
        response = requests.get(notifications_url, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        logger.error(f"Failed to fetch RBI notifications page: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    circulars = []

    # RBI uses table-based layout for notifications
    for row in soup.select("table tr"):
        cols = row.find_all("td")
        if len(cols) < 3:
            continue
        link_tag = cols[1].find("a") if len(cols) > 1 else None
        if not link_tag:
            continue

        href = link_tag.get("href", "")
        if not href or not (href.endswith(".pdf") or "pdf" in href.lower()):
            continue

        full_url = urljoin(base_url, href)
        title = link_tag.get_text(strip=True)
        date = cols[0].get_text(strip=True) if cols else "Unknown"
        category = cols[2].get_text(strip=True) if len(cols) > 2 else "General"

        circulars.append({
            "title": title,
            "url": full_url,
            "date": date,
            "category": category,
        })

    logger.info(f"Found {len(circulars)} circulars on notifications page")
    return circulars


def download_pdf(url: str, filename: str | None = None) -> tuple[Path | None, bool]:
    """
    Download a PDF from URL.
    Returns: (local_path, is_new)  — is_new=True if file changed since last download
    """
    hashes = _load_hashes()

    if not filename:
        # Derive filename from URL
        parsed = urlparse(url)
        filename = Path(parsed.path).name or "document.pdf"
        if not filename.endswith(".pdf"):
            filename += ".pdf"

    dest = RAW_DIR / filename

    try:
        logger.info(f"Downloading: {url}")
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        content = resp.content
    except requests.RequestException as e:
        logger.error(f"Download failed for {url}: {e}")
        return None, False

    new_hash = _sha256_of_bytes(content)
    old_hash = hashes.get(filename)
    is_new = old_hash != new_hash

    if is_new:
        with open(dest, "wb") as f:
            f.write(content)
        hashes[filename] = new_hash
        _save_hashes(hashes)
        logger.info(f"{'NEW' if old_hash is None else 'UPDATED'} document saved: {dest}")
    else:
        logger.info(f"No change detected for: {filename}")

    return dest, is_new


def crawl_and_download(
    urls: list[str] | None = None,
    max_docs: int = 5,
) -> list[dict]:
    """
    Main crawler entry point.
    Scrapes RBI, downloads new/updated PDFs.
    Returns list of {path, title, url, is_new, category}
    """
    # For hackathon: also support passing direct PDF URLs
    if urls:
        results = []
        for url in urls:
            path, is_new = download_pdf(url)
            if path:
                results.append({
                    "path": str(path),
                    "title": Path(path).stem,
                    "url": url,
                    "is_new": is_new,
                    "category": "Direct",
                })
        return results

    # Scrape RBI website
    circulars = scrape_rbi_notifications()[:max_docs]
    results = []

    for circular in circulars:
        time.sleep(1)  # be polite to RBI servers
        safe_name = re.sub(r"[^\w\-_.]", "_", circular["title"])[:60] + ".pdf"
        path, is_new = download_pdf(circular["url"], safe_name)
        if path:
            results.append({
                "path": str(path),
                "title": circular["title"],
                "url": circular["url"],
                "is_new": is_new,
                "category": circular["category"],
                "date": circular["date"],
            })

    new_count = sum(1 for r in results if r["is_new"])
    logger.info(f"Crawl complete: {len(results)} docs, {new_count} new/updated")
    return results


#  Demo mode: use local sample PDFs 

def get_sample_docs() -> list[dict]:
    """
    For hackathon demo: return any PDFs already in data/raw/.
    No network call needed.
    """
    pdfs = list(RAW_DIR.glob("*.pdf"))
    logger.info(f"Demo mode: found {len(pdfs)} PDFs in {RAW_DIR}")
    return [
        {"path": str(p), "title": p.stem, "url": "", "is_new": True, "category": "Sample"}
        for p in pdfs
    ]