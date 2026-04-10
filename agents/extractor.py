import os
import tempfile

import fitz  # PyMuPDF
import requests


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;q=0.9,"
        "application/pdf,image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}


def _referer_for(url: str) -> str:
    """Derive a plausible Referer header for *url* — helps bypass strict servers like MCA."""
    try:
        from urllib.parse import urlparse
        parsed = urlparse(url)
        if "mca.gov.in" in parsed.netloc:
            return "https://www.mca.gov.in/content/mca/global/en/acts-rules/ebooks/circulars.html"
        if "rbi.org.in" in parsed.netloc or "rbidocs.rbi.org.in" in parsed.netloc:
            return "https://rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx"
        if "sebi.gov.in" in parsed.netloc:
            return "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=1&ssid=7&smid=0"
        return f"{parsed.scheme}://{parsed.netloc}/"
    except Exception:
        return ""


class PDFExtractor:
    """Pure PDF processing agent — no LLM calls."""

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def extract_text(self, pdf_path: str) -> str:
        """Open a local PDF with fitz, concatenate page text, return stripped result."""
        try:
            doc = fitz.open(pdf_path)
            pages_text = []
            for page in doc:
                pages_text.append(page.get_text())
            doc.close()
            return "\n".join(pages_text).strip()
        except Exception as e:
            print(f"[Extractor] Failed to extract text from '{pdf_path}': {e}")
            return ""

    def extract_with_metadata(self, pdf_path: str) -> dict:
        """Return a dict with text, page_count, metadata, and table of contents."""
        result = {
            "text": "",
            "page_count": 0,
            "metadata": {},
            "toc": [],
        }
        try:
            doc = fitz.open(pdf_path)
            pages_text = []
            for page in doc:
                pages_text.append(page.get_text())
            result["text"] = "\n".join(pages_text).strip()
            result["page_count"] = doc.page_count
            result["metadata"] = doc.metadata
            result["toc"] = doc.get_toc()
            doc.close()
        except Exception as e:
            print(f"[Extractor] Failed to extract metadata from '{pdf_path}': {e}")
        return result

    def download_and_extract(self, url: str) -> str:
        """Download a PDF from *url*, extract its text, clean up the temp file.

        Uses browser-style headers (including a Referer) to bypass strict
        government servers like MCA that otherwise return 403 Forbidden.
        """
        tmp_path = None
        try:
            headers = dict(HEADERS)
            referer = _referer_for(url)
            if referer:
                headers["Referer"] = referer

            # Use a session with the headers pre-set (some servers check cookies)
            session = requests.Session()
            session.headers.update(headers)

            # First, hit the referer page to establish cookies (helps with MCA)
            if referer and "mca.gov.in" in url:
                try:
                    session.get(referer, timeout=20)
                except Exception:
                    pass

            response = session.get(url, timeout=60, allow_redirects=True)
            response.raise_for_status()

            content = response.content
            if not content or len(content) < 100:
                print(f"[Extractor] Downloaded content from '{url}' is empty or too small.")
                return ""

            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_file:
                tmp_file.write(content)
                tmp_path = tmp_file.name

            return self.extract_text(tmp_path)
        except Exception as e:
            print(f"[Extractor] Failed to download and extract PDF from '{url}': {e}")
            return ""
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception as cleanup_err:
                    print(f"[Extractor] Could not delete temp file '{tmp_path}': {cleanup_err}")
