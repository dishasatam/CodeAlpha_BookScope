"""
BookScope - Pagination Discovery Module
Handles dynamic detection of pagination links, page counts,
and next-page URL resolution without hardcoded limits.
"""

import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from typing import Optional, Tuple, Dict, Any


def extract_pagination_info(html_content: str, current_page_url: str) -> Dict[str, Any]:
    """
    Parses the pagination control element (<ul class="pager">) from a catalogue page.

    Args:
        html_content: Raw HTML text of the catalogue page.
        current_page_url: Current page URL for resolving relative next links.

    Returns:
        Dictionary containing:
            - current_page (int or None)
            - total_pages (int or None)
            - next_page_url (str or None)
            - has_next (bool)
    """
    info = {
        "current_page": None,
        "total_pages": None,
        "next_page_url": None,
        "has_next": False,
    }

    if not html_content:
        return info

    soup = BeautifulSoup(html_content, "html.parser")
    pager = soup.select_one("ul.pager")
    if not pager:
        return info

    # 1. Parse current page number and total pages: "Page X of Y"
    current_li = pager.select_one("li.current")
    if current_li:
        text = current_li.get_text(strip=True)
        # Regex to capture "Page (\d+) of (\d+)"
        match = re.search(r"Page\s+(\d+)\s+of\s+(\d+)", text, re.IGNORECASE)
        if match:
            info["current_page"] = int(match.group(1))
            info["total_pages"] = int(match.group(2))

    # 2. Extract next page relative link and convert to absolute URL
    next_li = pager.select_one("li.next a")
    if next_li and next_li.get("href"):
        rel_next = next_li.get("href")
        info["next_page_url"] = urljoin(current_page_url, rel_next)
        info["has_next"] = True
    else:
        info["has_next"] = False
        info["next_page_url"] = None

    return info


def get_next_page_url(html_content: str, current_page_url: str) -> Optional[str]:
    """
    Convenience function to extract only the absolute URL of the next page.
    """
    info = extract_pagination_info(html_content, current_page_url)
    return info["next_page_url"]
