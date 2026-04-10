import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


class RBIScraper:
    INDEX_URL = "https://rbi.org.in/Scripts/BS_CircularIndexDisplay.aspx"
    BASE_URL = "https://rbi.org.in"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": (
            "text/html,application/xhtml+xml,application/xml;"
            "q=0.9,image/webp,*/*;q=0.8"
        ),
        "Accept-Language": "en-US,en;q=0.9",
    }

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _resolve_url(self, href: str, base: str = None) -> str:
        """Return an absolute URL, resolving against *base* (or BASE_URL)."""
        if not href:
            return ""
        base = base or self.BASE_URL
        # Already absolute
        if href.startswith("http://") or href.startswith("https://"):
            return href
        return urljoin(base, href)

    def _find_circular_table(self, soup: BeautifulSoup):
        """
        Try multiple strategies to locate the circular index table.
        Returns a <table> Tag or None.
        """
        # 1. Known id patterns used on RBI ASP.NET pages
        for tbl_id in ("tblData", "GridView1", "ctl00_ContentPlaceHolder1_GridView1"):
            tbl = soup.find("table", id=tbl_id)
            if tbl:
                return tbl

        # 2. Class-based hints
        for cls in ("tablebg", "table", "grid"):
            tbl = soup.find("table", class_=cls)
            if tbl:
                return tbl

        # 3. Any table that has > 5 rows (likely the data table, not layout)
        for tbl in soup.find_all("table"):
            rows = tbl.find_all("tr")
            if len(rows) > 5:
                return tbl

        # 4. Last-table fallback
        tables = soup.find_all("table")
        if tables:
            return tables[-1]

        return None

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def scrape_circulars(self) -> list[dict]:
        """
        Fetch page 1 of the RBI circular index and return a list of dicts.

        Each dict contains:
            id          - circular number string
            title       - subject / title of the circular
            date        - date string as found on the page
            department  - department name
            detail_url  - absolute URL to the detail page
            source      - "RBI"
            pdf_links   - empty list (populated lazily by get_pdf_links)
        """
        circulars: list[dict] = []
        try:
            response = requests.get(
                self.INDEX_URL,
                headers=self.HEADERS,
                timeout=30,
            )
            response.raise_for_status()
            time.sleep(1)

            soup = BeautifulSoup(response.text, "html.parser")
            table = self._find_circular_table(soup)

            if table is None:
                print("[RBI] Could not locate a circular table on the index page.")
                return circulars

            rows = table.find_all("tr")
            for row in rows:
                cells = row.find_all("td")
                # Need at least 4 columns; skip header rows (<th> only)
                if len(cells) < 4:
                    continue

                # Col 0 — Circular Number (may be wrapped in <a>)
                anchor = cells[0].find("a")
                circular_number = (
                    anchor.get_text(strip=True)
                    if anchor
                    else cells[0].get_text(strip=True)
                )

                # Resolve detail URL from the anchor in col 0
                detail_url = ""
                if anchor and anchor.get("href"):
                    detail_url = self._resolve_url(anchor["href"])

                date_text = cells[1].get_text(strip=True)
                department = cells[2].get_text(strip=True)
                subject = cells[3].get_text(strip=True)

                # Skip completely empty rows
                if not circular_number and not subject:
                    continue

                circulars.append(
                    {
                        "id": circular_number,
                        "title": subject,
                        "date": date_text,
                        "department": department,
                        "detail_url": detail_url,
                        "source": "RBI",
                        "pdf_links": [],
                    }
                )

        except Exception as exc:
            print(f"[RBI] Error scraping circulars: {exc}")

        return circulars

    def get_detail_page(self, detail_url: str) -> str:
        """
        Fetch the HTML of a circular detail page.
        Returns an empty string on any failure.
        """
        try:
            response = requests.get(
                detail_url,
                headers=self.HEADERS,
                timeout=30,
            )
            response.raise_for_status()
            return response.text
        except Exception as exc:
            print(f"[RBI] Error fetching detail page {detail_url}: {exc}")
            return ""

    def get_pdf_links(self, detail_url: str) -> list[str]:
        """
        Extract and return deduplicated absolute PDF URLs from a detail page.

        Handles:
          - Relative URLs (resolved against detail_url's origin or BASE_URL)
          - rbidocs.rbi.org.in paths
        """
        pdf_links: list[str] = []
        try:
            html = self.get_detail_page(detail_url)
            if not html:
                return pdf_links

            soup = BeautifulSoup(html, "html.parser")

            # Determine base for resolution: prefer <base href> if present
            base_tag = soup.find("base", href=True)
            page_base = base_tag["href"] if base_tag else detail_url

            seen: set[str] = set()

            for anchor in soup.find_all("a", href=True):
                href: str = anchor["href"]

                # Only interested in PDF links
                if not href.lower().endswith(".pdf"):
                    continue

                # Handle rbidocs.rbi.org.in paths that may be scheme-relative
                if href.startswith("//rbidocs.rbi.org.in"):
                    href = "https:" + href
                elif href.startswith("/rbidocs") or "rbidocs.rbi.org.in" in href:
                    # Could be a full URL already or an absolute path
                    if not href.startswith("http"):
                        href = "https://rbidocs.rbi.org.in" + (
                            href if href.startswith("/") else "/" + href
                        )
                else:
                    href = self._resolve_url(href, base=page_base)

                if href and href not in seen:
                    seen.add(href)
                    pdf_links.append(href)

        except Exception as exc:
            print(f"[RBI] Error extracting PDF links from {detail_url}: {exc}")

        return pdf_links
