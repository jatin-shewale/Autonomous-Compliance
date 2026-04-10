import time
import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


class SEBIScraper:
    LISTING_URL = (
        "https://www.sebi.gov.in/sebiweb/home/HomeAction.do"
        "?doListing=yes&sid=1&ssid=7&smid=0"
    )
    BASE_URL = "https://www.sebi.gov.in"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Connection": "keep-alive",
    }

    # SEBI listing returns 25 items per page
    PAGE_SIZE = 25

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def scrape_circulars(self, pages: int = 2) -> list[dict]:
        """
        Fetch ``pages`` pages of SEBI circulars from the listing URL.

        Pagination is achieved by appending ``&start=0``, ``&start=25``, etc.
        Each page is parsed via :meth:`_parse_page`.

        Returns a flat list of dicts, each containing:
            id, title, date, detail_url, source, pdf_links
        """
        all_circulars: list[dict] = []

        for page_index in range(pages):
            start = page_index * self.PAGE_SIZE
            url = f"{self.LISTING_URL}&start={start}"

            try:
                response = requests.get(
                    url, headers=self.HEADERS, timeout=30
                )
                response.raise_for_status()
            except requests.RequestException as exc:
                print(f"[SEBI] Failed to fetch listing page (start={start}): {exc}")
                if page_index < pages - 1:
                    time.sleep(1)
                continue

            page_circulars = self._parse_page(response.text)
            all_circulars.extend(page_circulars)

            if page_index < pages - 1:
                time.sleep(1)

        return all_circulars

    def get_detail_page(self, detail_url: str) -> str:
        """
        Fetch the full HTML of a circular detail page.

        Returns the raw HTML string, or an empty string on failure.
        """
        try:
            full_url = urljoin(self.BASE_URL, detail_url)
            response = requests.get(
                full_url, headers=self.HEADERS, timeout=30
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as exc:
            print(f"[SEBI] Failed to fetch detail page '{detail_url}': {exc}")
            return ""

    def get_pdf_links(self, detail_url: str) -> list[str]:
        """
        Find all PDF attachment URLs on a circular detail page.

        Relative links are resolved against BASE_URL.
        Duplicate URLs are removed while preserving order.

        Returns a list of absolute PDF URL strings.
        """
        try:
            html = self.get_detail_page(detail_url)
            if not html:
                return []

            soup = BeautifulSoup(html, "html.parser")
            seen: set[str] = set()
            pdf_links: list[str] = []

            for tag in soup.find_all("a", href=True):
                href: str = tag["href"].strip()
                if href.lower().endswith(".pdf"):
                    absolute = urljoin(self.BASE_URL, href)
                    if absolute not in seen:
                        seen.add(absolute)
                        pdf_links.append(absolute)

            return pdf_links
        except Exception as exc:
            print(f"[SEBI] Failed to extract PDF links from '{detail_url}': {exc}")
            return []

    # ------------------------------------------------------------------ #
    #  Private helpers                                                     #
    # ------------------------------------------------------------------ #

    def _parse_page(self, html: str) -> list[dict]:
        """
        Parse one listing page and return a list of circular dicts.

        Strategy 1 — div.listedInfo with <li> elements (primary).
        Strategy 2 — table-based fallback when the first yields nothing.
        """
        try:
            soup = BeautifulSoup(html, "html.parser")

            circulars = self._parse_div_listing(soup)
            if not circulars:
                circulars = self._parse_table_listing(soup)

            return circulars
        except Exception as exc:
            print(f"[SEBI] Failed to parse listing page: {exc}")
            return []

    # -- Strategy 1: div.listedInfo ------------------------------------ #

    def _parse_div_listing(self, soup: BeautifulSoup) -> list[dict]:
        """Parse circulars from a div.listedInfo > ul > li structure."""
        circulars: list[dict] = []

        try:
            container = soup.find("div", class_="listedInfo")
            if not container:
                return []

            items = container.find_all("li")
            for item in items:
                circular = self._extract_from_li(item)
                if circular:
                    circulars.append(circular)
        except Exception as exc:
            print(f"[SEBI] Error in div-based parser: {exc}")

        return circulars

    def _extract_from_li(self, li_tag) -> dict | None:
        """Extract circular metadata from a single <li> element."""
        try:
            anchor = li_tag.find("a", href=True)
            if not anchor:
                return None

            href: str = anchor["href"].strip()
            title: str = anchor.get_text(separator=" ", strip=True)
            detail_url: str = urljoin(self.BASE_URL, href)

            # Derive an ID from the URL slug (last non-empty path segment)
            slug = _slug_from_url(href)

            # Date: look for a <span> or any sibling text that looks like a date
            date_str = _extract_date_from_tag(li_tag)

            pdf_links = self.get_pdf_links(detail_url)

            return {
                "id": slug,
                "title": title,
                "date": date_str,
                "detail_url": detail_url,
                "source": "SEBI",
                "pdf_links": pdf_links,
            }
        except Exception as exc:
            print(f"[SEBI] Error extracting from <li>: {exc}")
            return None

    # -- Strategy 2: table fallback ------------------------------------ #

    def _parse_table_listing(self, soup: BeautifulSoup) -> list[dict]:
        """Parse circulars from an HTML table structure (fallback)."""
        circulars: list[dict] = []

        try:
            # Try the first table that contains anchor tags with hrefs
            tables = soup.find_all("table")
            target_table = None
            for table in tables:
                if table.find("a", href=True):
                    target_table = table
                    break

            if not target_table:
                return []

            rows = target_table.find_all("tr")
            for row in rows:
                cells = row.find_all(["td", "th"])
                if not cells:
                    continue

                anchor = row.find("a", href=True)
                if not anchor:
                    continue

                href: str = anchor["href"].strip()
                title: str = anchor.get_text(separator=" ", strip=True)
                detail_url: str = urljoin(self.BASE_URL, href)
                slug = _slug_from_url(href)

                # Scan all cells for a date string
                date_str = ""
                for cell in cells:
                    candidate = _extract_date_from_tag(cell)
                    if candidate:
                        date_str = candidate
                        break

                pdf_links = self.get_pdf_links(detail_url)

                circulars.append(
                    {
                        "id": slug,
                        "title": title,
                        "date": date_str,
                        "detail_url": detail_url,
                        "source": "SEBI",
                        "pdf_links": pdf_links,
                    }
                )
        except Exception as exc:
            print(f"[SEBI] Error in table-based parser: {exc}")

        return circulars


# ------------------------------------------------------------------ #
#  Module-level helpers                                               #
# ------------------------------------------------------------------ #

# Matches common date patterns found on SEBI pages, e.g.:
#   "Apr 10, 2026"  "10-04-2026"  "10/04/2026"  "April 10, 2026"
_DATE_PATTERN = re.compile(
    r"""
    (?:
        \d{1,2}[\-/]\d{1,2}[\-/]\d{2,4}   # dd-mm-yyyy or dd/mm/yyyy
        |
        [A-Za-z]{3,9}\s+\d{1,2},?\s+\d{4}  # Month dd, yyyy
        |
        \d{1,2}\s+[A-Za-z]{3,9}\s+\d{4}    # dd Month yyyy
    )
    """,
    re.VERBOSE,
)


def _extract_date_from_tag(tag) -> str:
    """Return the first date-like string found inside *tag*, or ''."""
    text = tag.get_text(separator=" ", strip=True)
    match = _DATE_PATTERN.search(text)
    return match.group(0).strip() if match else ""


def _slug_from_url(url: str) -> str:
    """
    Derive a short identifier from a URL.

    Uses the last non-empty path segment, falling back to the full URL
    if the path is trivial.
    """
    try:
        path = urlparse(url).path
        # Strip trailing slashes and take the last segment
        segments = [s for s in path.split("/") if s]
        if segments:
            return segments[-1]
    except Exception:
        pass
    return url
