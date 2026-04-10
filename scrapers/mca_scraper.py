"""
MCA (Ministry of Corporate Affairs) Circular Scraper.

Primary source : MCA official site (Selenium / JS-rendered)
Fallback source: TaxGuru MCA circulars page (BeautifulSoup / static HTML)
"""

import time
import uuid
import requests
from bs4 import BeautifulSoup


class MCAScraper:
    MCA_URL = (
        "https://www.mca.gov.in/content/mca/global/en/acts-rules/ebooks/circulars.html"
    )
    TAXGURU_URL = "https://taxguru.in/company-law/circular/"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scrape_circulars(self) -> list[dict]:
        """Return a list of circular dicts.

        Attempts Selenium first; falls back to TaxGuru on failure / absence.
        """
        try:
            results = self._try_selenium()
            if results:
                return results
            print("[MCA] Selenium returned no results — falling back to TaxGuru.")
        except Exception as exc:
            print(f"[MCA] Selenium attempt raised an unexpected error: {exc}")

        return self._scrape_taxguru()

    # ------------------------------------------------------------------
    # Primary: Selenium (JS-rendered MCA page)
    # ------------------------------------------------------------------

    def _try_selenium(self) -> list[dict]:
        """Scrape MCA circulars using headless Chrome via Selenium.

        Returns an empty list if selenium is not installed or the page
        yields no usable data (caller will fall back to TaxGuru).
        """
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.common.by import By
        except ImportError:
            print("[MCA] selenium is not installed — skipping Selenium scrape.")
            return []

        driver = None
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument(f"user-agent={self.HEADERS['User-Agent']}")

            driver = webdriver.Chrome(options=chrome_options)
            driver.set_page_load_timeout(30)
            driver.get(self.MCA_URL)

            # Wait for JS to render the page
            time.sleep(5)

            circulars: list[dict] = []

            # Collect all anchor tags that point to PDF files
            anchors = driver.find_elements(By.TAG_NAME, "a")
            for anchor in anchors:
                try:
                    href = anchor.get_attribute("href") or ""
                    text = (anchor.text or "").strip()
                    if not href:
                        continue
                    if href.lower().endswith(".pdf") or "pdf" in href.lower():
                        circulars.append(
                            {
                                "id": str(uuid.uuid4()),
                                "title": text if text else href.split("/")[-1],
                                "date": "",
                                "detail_url": href,
                                "source": "MCA",
                                "pdf_links": [href],
                            }
                        )
                except Exception as link_exc:
                    print(f"[MCA] Error reading anchor element: {link_exc}")
                    continue

            print(f"[MCA] Selenium scraped {len(circulars)} PDF link(s) from MCA.")
            return circulars

        except Exception as exc:
            print(f"[MCA] Selenium scrape failed: {exc}")
            return []
        finally:
            if driver is not None:
                try:
                    driver.quit()
                except Exception as quit_exc:
                    print(f"[MCA] Error quitting WebDriver: {quit_exc}")

    # ------------------------------------------------------------------
    # Fallback: BeautifulSoup (TaxGuru static page)
    # ------------------------------------------------------------------

    def _scrape_taxguru(self) -> list[dict]:
        """Scrape MCA circulars from TaxGuru using BeautifulSoup.

        Strategy 1 — article elements with heading + link.
        Strategy 2 — generic <a> link extraction as a last resort.
        """
        try:
            response = requests.get(
                self.TAXGURU_URL, headers=self.HEADERS, timeout=30
            )
            response.raise_for_status()
        except Exception as exc:
            print(f"[MCA] TaxGuru HTTP request failed: {exc}")
            return []

        try:
            soup = BeautifulSoup(response.text, "lxml")
            circulars: list[dict] = []

            # ----------------------------------------------------------
            # Strategy 1: article / post elements (TaxGuru blog layout)
            # ----------------------------------------------------------
            articles = soup.find_all("article")
            if articles:
                for article in articles:
                    try:
                        # Title: prefer heading tags, then any link text
                        heading = article.find(["h1", "h2", "h3", "h4"])
                        title = heading.get_text(strip=True) if heading else ""

                        # Primary link (detail page)
                        link_tag = article.find("a", href=True)
                        detail_url = link_tag["href"] if link_tag else ""
                        if not title and link_tag:
                            title = link_tag.get_text(strip=True)

                        # Date: look for <time> or common date classes
                        date_tag = article.find("time")
                        if date_tag:
                            date = (
                                date_tag.get("datetime")
                                or date_tag.get_text(strip=True)
                            )
                        else:
                            date_span = article.find(
                                class_=lambda c: c and "date" in c.lower()
                                if c
                                else False
                            )
                            date = (
                                date_span.get_text(strip=True) if date_span else ""
                            )

                        # PDF links within the article
                        pdf_links = [
                            a["href"]
                            for a in article.find_all("a", href=True)
                            if a["href"].lower().endswith(".pdf")
                            or "pdf" in a["href"].lower()
                        ]

                        if not detail_url and not pdf_links:
                            continue

                        circulars.append(
                            {
                                "id": str(uuid.uuid4()),
                                "title": title or detail_url,
                                "date": date,
                                "detail_url": detail_url,
                                "source": "MCA",
                                "pdf_links": pdf_links,
                            }
                        )
                    except Exception as article_exc:
                        print(
                            f"[MCA] Error parsing TaxGuru article element: {article_exc}"
                        )
                        continue

                if circulars:
                    print(
                        f"[MCA] TaxGuru (article strategy) scraped "
                        f"{len(circulars)} circular(s)."
                    )
                    return circulars

            # ----------------------------------------------------------
            # Strategy 2: generic link extraction
            # ----------------------------------------------------------
            print(
                "[MCA] No article elements found on TaxGuru — "
                "falling back to generic link extraction."
            )
            for a_tag in soup.find_all("a", href=True):
                try:
                    href = a_tag["href"]
                    text = a_tag.get_text(strip=True)

                    # Filter: keep links that look like MCA / circular content
                    lower_href = href.lower()
                    lower_text = text.lower()
                    is_relevant = (
                        "circular" in lower_href
                        or "circular" in lower_text
                        or "mca" in lower_href
                        or lower_href.endswith(".pdf")
                    )
                    if not is_relevant or not text:
                        continue

                    pdf_links = [href] if lower_href.endswith(".pdf") else []

                    circulars.append(
                        {
                            "id": str(uuid.uuid4()),
                            "title": text,
                            "date": "",
                            "detail_url": href,
                            "source": "MCA",
                            "pdf_links": pdf_links,
                        }
                    )
                except Exception as link_exc:
                    print(
                        f"[MCA] Error parsing TaxGuru link element: {link_exc}"
                    )
                    continue

            print(
                f"[MCA] TaxGuru (generic link strategy) scraped "
                f"{len(circulars)} link(s)."
            )
            return circulars

        except Exception as parse_exc:
            print(f"[MCA] TaxGuru page parsing failed: {parse_exc}")
            return []
