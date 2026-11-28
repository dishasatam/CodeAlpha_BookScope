"""
BookScope - HTML Parser Module
Extracts book details, pagination metadata, and catalogue information
from raw HTML using BeautifulSoup.
"""

import re
from datetime import datetime, timezone
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from typing import Dict, Any, Optional, List


# Mapping written word star ratings to numeric values
RATING_MAP = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
}


def parse_star_rating(rating_element) -> Optional[int]:
    """
    Extracts numerical star rating from class names such as 'star-rating Three'.
    """
    if not rating_element:
        return None
    classes = rating_element.get("class", [])
    for cls in classes:
        cls_lower = cls.lower()
        if cls_lower in RATING_MAP:
            return RATING_MAP[cls_lower]
    return None


def parse_stock_quantity(text: str) -> Optional[int]:
    """
    Extracts numeric stock quantity from text like 'In stock (22 available)'.
    """
    if not text:
        return None
    match = re.search(r"(\d+)\s+available", text, re.IGNORECASE)
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            return None
    return None


def parse_book_card(card_element, page_url: str) -> Dict[str, Any]:
    """
    Parses a single <article class="product_pod"> element from a catalogue listing page.

    Args:
        card_element: BeautifulSoup Tag representing the product pod.
        page_url: The URL of the catalogue page (used to resolve relative links).

    Returns:
        Dictionary containing extracted raw book data.
    """
    data = {
        "title": None,
        "price_raw": None,
        "star_rating_raw": None,
        "star_rating": None,
        "availability_raw": None,
        "product_url": None,
        "image_url": None,
        "source_url": page_url,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }

    if not card_element:
        return data

    # 1. Book Title (Check title attribute first as visible text is truncated)
    title_tag = card_element.select_one("h3 a")
    if title_tag:
        data["title"] = title_tag.get("title") or title_tag.get_text(strip=True)
        # 2. Product URL (Resolve relative link against page_url)
        rel_href = title_tag.get("href")
        if rel_href:
            data["product_url"] = urljoin(page_url, rel_href)

    # 3. Image URL
    img_tag = card_element.select_one("div.image_container img")
    if img_tag and img_tag.get("src"):
        data["image_url"] = urljoin(page_url, img_tag.get("src"))

    # 4. Star Rating
    rating_tag = card_element.select_one("p.star-rating")
    if rating_tag:
        classes = rating_tag.get("class", [])
        # Classes look like ['star-rating', 'Three']
        for cls in classes:
            if cls.lower() != "star-rating":
                data["star_rating_raw"] = cls
                break
        data["star_rating"] = parse_star_rating(rating_tag)

    # 5. Price
    price_tag = card_element.select_one("p.price_color")
    if price_tag:
        data["price_raw"] = price_tag.get_text(strip=True)

    # 6. Availability
    avail_tag = card_element.select_one("p.instock.availability")
    if avail_tag:
        data["availability_raw"] = avail_tag.get_text(strip=True)

    return data


def parse_detail_page(html_content: str, product_url: str) -> Dict[str, Any]:
    """
    Parses a single book's product detail page to extract category,
    exact stock quantity, UPC, and product description.

    Args:
        html_content: Raw HTML text of the book's detail page.
        product_url: Full URL of the book detail page.

    Returns:
        Dictionary containing extracted detail fields.
    """
    details = {
        "category": None,
        "stock_quantity": None,
        "upc": None,
        "description": None,
    }

    soup = BeautifulSoup(html_content, "html.parser")

    # 1. Category from Breadcrumbs: Home > Books > [Category] > Book Title
    breadcrumb_links = soup.select("ul.breadcrumb li a")
    if len(breadcrumb_links) >= 3:
        # The 3rd link (index 2) is the category
        details["category"] = breadcrumb_links[2].get_text(strip=True)
    elif len(breadcrumb_links) == 2:
        details["category"] = breadcrumb_links[1].get_text(strip=True)

    # 2. Product Description
    # Usually located in <div id="product_description"> followed by <p>
    desc_header = soup.find("div", id="product_description")
    if desc_header:
        desc_p = desc_header.find_next_sibling("p")
        if desc_p:
            details["description"] = desc_p.get_text(strip=True)

    # 3. Product Information Table (UPC & Stock/Availability)
    table_rows = soup.select("table.table-striped tr")
    for tr in table_rows:
        th = tr.find("th")
        td = tr.find("td")
        if not th or not td:
            continue
        header = th.get_text(strip=True).lower()
        val = td.get_text(strip=True)
        if "upc" in header:
            details["upc"] = val
        elif "availability" in header:
            qty = parse_stock_quantity(val)
            if qty is not None:
                details["stock_quantity"] = qty

    # Fallback for stock quantity in main block if table wasn't present
    if details["stock_quantity"] is None:
        main_avail = soup.select_one("p.instock.availability")
        if main_avail:
            details["stock_quantity"] = parse_stock_quantity(main_avail.get_text(strip=True))

    return details


def parse_catalogue_page(html_content: str, page_url: str) -> List[Dict[str, Any]]:
    """
    Extracts all book cards from a catalogue page HTML content.

    Args:
        html_content: Raw HTML string of the catalogue page.
        page_url: The URL of the page.

    Returns:
        List of parsed book dictionaries.
    """
    soup = BeautifulSoup(html_content, "html.parser")
    book_cards = soup.select("article.product_pod")
    books = []
    for card in book_cards:
        book_data = parse_book_card(card, page_url)
        books.append(book_data)
    return books
