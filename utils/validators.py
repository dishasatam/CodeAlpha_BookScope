"""
BookScope - Data Validators Module
Provides validation functions for book records, URLs, ratings, and price fields.
"""

import re
from urllib.parse import urlparse
from typing import Dict, Any, Tuple, List, Optional


def is_valid_url(url: Optional[str]) -> bool:
    """
    Checks if a URL has a valid HTTP/HTTPS scheme and network location.
    """
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def is_valid_price(price: Any) -> bool:
    """
    Validates whether a price is a non-negative float or int.
    """
    if price is None:
        return False
    try:
        val = float(price)
        return val >= 0.0
    except (ValueError, TypeError):
        return False


def is_valid_rating(rating: Any) -> bool:
    """
    Validates whether a rating is an integer between 1 and 5.
    """
    if rating is None:
        return False
    try:
        val = int(rating)
        return 1 <= val <= 5
    except (ValueError, TypeError):
        return False


def validate_book_record(record: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validates a single book record dictionary against essential data quality rules.

    Args:
        record: Dictionary representing a scraped book.

    Returns:
        Tuple of (is_valid: bool, error_messages: List[str])
    """
    errors = []

    # Title check
    title = record.get("title")
    if not title or not isinstance(title, str) or not title.strip():
        errors.append("Missing or empty book title.")

    # Product URL check
    prod_url = record.get("product_url")
    if not is_valid_url(prod_url):
        errors.append(f"Invalid product URL: '{prod_url}'")

    # Image URL check (if present)
    img_url = record.get("image_url")
    if img_url and not is_valid_url(img_url):
        errors.append(f"Invalid image URL: '{img_url}'")

    # Star rating check (if present)
    rating = record.get("star_rating")
    if rating is not None and not is_valid_rating(rating):
        errors.append(f"Star rating out of valid range (1-5): '{rating}'")

    return (len(errors) == 0, errors)
