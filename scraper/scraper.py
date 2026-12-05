"""
BookScope - Web Scraper Module
Handles HTTP sessions, request execution with retry logic, rate limiting,
pagination navigation, and orchestration of catalogue & detail page scraping.
"""

import time
import logging
from typing import List, Dict, Any, Optional, Callable, Tuple
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from scraper.parser import parse_catalogue_page, parse_detail_page
from scraper.pagination import extract_pagination_info


logger = logging.getLogger("BookScope.Scraper")

BASE_URL = "https://books.toscrape.com/"
DEFAULT_USER_AGENT = "BookScope-DataAnalytics/1.0 (+https://github.com/dishasatam/CodeAlpha_BookScope)"


class BookScraper:
    """
    Robust HTTP scraper for books.toscrape.com.
    Manages session pooling, polite delays, pagination, and structured extraction.
    """

    def __init__(
        self,
        base_url: str = BASE_URL,
        delay_seconds: float = 0.2,
        timeout: int = 10,
        max_retries: int = 3,
        user_agent: str = DEFAULT_USER_AGENT
    ):
        self.base_url = base_url
        self.delay_seconds = delay_seconds
        self.timeout = timeout
        self.user_agent = user_agent

        # Configure resilient HTTP session with exponential backoff retries
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        })

        retries = Retry(
            total=max_retries,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
            raise_on_status=False
        )
        adapter = HTTPAdapter(max_retries=retries)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def fetch_url(self, url: str) -> Optional[str]:
        """
        Fetches the HTML text of a given URL safely.

        Args:
            url: The absolute or relative web address.

        Returns:
            HTML string if successful, None otherwise.
        """
        try:
            if self.delay_seconds > 0:
                time.sleep(self.delay_seconds)  # Polite request interval
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding or "utf-8"
            return response.text
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return None

    def scrape_page(
        self,
        page_url: str,
        fetch_details: bool = False,
        detail_progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Scrapes all books listed on a single catalogue page and extracts pagination metadata.

        Args:
            page_url: The URL of the catalogue page to scrape.
            fetch_details: If True, visits each book's individual page to retrieve
                           category, description, exact stock, and UPC.
            detail_progress_callback: Optional callback func(book_idx, total_on_page, title).

        Returns:
            Tuple of (books_list, pagination_info_dict)
        """
        logger.info(f"Scraping catalogue page: {page_url}")
        html = self.fetch_url(page_url)
        if not html:
            logger.warning(f"Empty or unreachable page: {page_url}")
            return [], {"failed_details_count": 0}

        books = parse_catalogue_page(html, page_url)
        pagination_info = extract_pagination_info(html, page_url)
        failed_details = 0
        logger.info(f"Found {len(books)} books on {page_url}")

        if fetch_details:
            total_on_page = len(books)
            for idx, book in enumerate(books, start=1):
                product_url = book.get("product_url")
                if product_url:
                    logger.debug(f"Fetching details ({idx}/{total_on_page}): {book.get('title')}")
                    if detail_progress_callback and (idx == 1 or idx % 5 == 0 or idx == total_on_page):
                        detail_progress_callback(idx, total_on_page, book.get("title") or "Book")
                    detail_html = self.fetch_url(product_url)
                    if detail_html:
                        details = parse_detail_page(detail_html, product_url)
                        book.update(details)
                    else:
                        failed_details += 1
                else:
                    failed_details += 1

        pagination_info["failed_details_count"] = failed_details
        return books, pagination_info

    def scrape_catalogue(
        self,
        max_pages: Optional[int] = None,
        fetch_details: bool = False,
        progress_callback: Optional[Callable[[int, int, int, str], None]] = None
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Navigates through catalogue pages dynamically using next-page links.

        Args:
            max_pages: Maximum number of pages to scrape (None means all available pages).
            fetch_details: Whether to visit each book detail page.
            progress_callback: Optional callback func(page_idx, total_pages, total_books, status_msg).

        Returns:
            Tuple of (all_books_list, scrape_summary_stats)
        """
        start_time = time.time()
        all_books: List[Dict[str, Any]] = []
        current_url: Optional[str] = self.base_url
        pages_processed = 0
        discovered_total_pages = 1
        failed_pages = []
        failed_details_total = 0

        logger.info(f"Starting catalogue scrape (max_pages={max_pages}, fetch_details={fetch_details})")

        while current_url:
            pages_processed += 1
            target_total = max_pages or discovered_total_pages
            if progress_callback:
                progress_callback(
                    pages_processed,
                    target_total,
                    len(all_books),
                    f"Scraping catalogue page {pages_processed}..."
                )

            def _on_detail(idx: int, total_on_page: int, title: str) -> None:
                if progress_callback:
                    progress_callback(
                        pages_processed,
                        max_pages or discovered_total_pages,
                        len(all_books) + idx,
                        f"Page {pages_processed}: fetching details ({idx}/{total_on_page}) - {title[:38]}"
                    )

            page_books, pagination_info = self.scrape_page(
                current_url,
                fetch_details=fetch_details,
                detail_progress_callback=_on_detail if fetch_details else None,
            )
            if not page_books:
                failed_pages.append(current_url)
            else:
                failed_details_total += pagination_info.get("failed_details_count", 0)

            all_books.extend(page_books)

            # Update discovered total pages
            if pagination_info.get("total_pages"):
                discovered_total_pages = pagination_info["total_pages"]

            # Check if user reached max_pages limit
            if max_pages and pages_processed >= max_pages:
                logger.info(f"Reached user-specified max_pages limit ({max_pages}).")
                break

            # Advance to next page URL
            current_url = pagination_info.get("next_page_url")

        elapsed_time = round(time.time() - start_time, 2)
        summary = {
            "pages_scraped": pages_processed,
            "total_pages_discovered": discovered_total_pages,
            "total_books_scraped": len(all_books),
            "successful_records": len(all_books),
            "failed_pages_count": len(failed_pages),
            "failed_pages": failed_pages,
            "failed_details_count": failed_details_total,
            "failed_records": len(failed_pages) + failed_details_total,
            "elapsed_seconds": elapsed_time,
            "fetch_details": fetch_details,
        }

        if progress_callback:
            progress_callback(
                pages_processed,
                max_pages or discovered_total_pages,
                len(all_books),
                f"Scraping complete: {len(all_books)} books collected across {pages_processed} pages."
            )

        logger.info(f"Scrape completed: {summary}")
        return all_books, summary

    def scrape_single_page_by_number(
        self,
        page_number: int = 1,
        fetch_details: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Convenience method to scrape a specific catalogue page by index (1 to 50).
        """
        if page_number == 1:
            target_url = self.base_url
        else:
            target_url = f"{self.base_url}catalogue/page-{page_number}.html"
        books, _ = self.scrape_page(target_url, fetch_details=fetch_details)
        return books

    def close(self) -> None:
        """Closes the underlying HTTP session."""
        if self.session:
            self.session.close()
