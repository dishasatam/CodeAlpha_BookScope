"""
BookScope - Data Cleaning Module
Cleans, normalizes, transforms, and validates scraped book datasets using Pandas.
"""

import re
import html
import logging
from typing import List, Dict, Any, Optional, Tuple, Union
import pandas as pd

from utils.validators import is_valid_url, validate_book_record

logger = logging.getLogger("BookScope.Cleaning")


def clean_price(price_val: Any) -> Optional[float]:
    """
    Strips currency symbols (e.g., £, $, €) and converts price string to numeric float.

    Examples:
        "£51.77" -> 51.77
        "$19.99" -> 19.99
        "50.00" -> 50.0
        None -> None
    """
    if price_val is None or pd.isna(price_val):
        return None
    if isinstance(price_val, (int, float)):
        return round(float(price_val), 2)

    text = str(price_val).strip()
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    if match:
        try:
            return round(float(match.group(1)), 2)
        except ValueError:
            return None
    return None


def clean_text(text: Optional[str]) -> Optional[str]:
    """
    Unescapes HTML entities, strips leading/trailing whitespace,
    and collapses multiple spaces into a single space.
    """
    if text is None or pd.isna(text):
        return None
    text = str(text)
    # Unescape HTML entities like &amp;, &#39;, &quot;
    text = html.unescape(text)
    # Replace newlines and excessive whitespace with single spaces
    text = re.sub(r"\s+", " ", text)
    cleaned = text.strip()
    return cleaned if cleaned else None


def clean_category(cat: Optional[str]) -> str:
    """
    Normalizes category names. Defaults to 'General' if empty.
    """
    cleaned = clean_text(cat)
    if not cleaned or cleaned.lower() in ("default", "books", "none", "nan"):
        return "General"
    return cleaned.title()


def clean_availability(avail_text: Optional[str]) -> Tuple[str, bool]:
    """
    Normalizes availability status into clean text and a boolean flag.

    Returns:
        (status_string, is_in_stock_bool)
    """
    cleaned = clean_text(avail_text)
    if not cleaned:
        return "Unknown", False

    lower = cleaned.lower()
    if "in stock" in lower:
        return "In Stock", True
    elif "out of stock" in lower or "unavailable" in lower:
        return "Out of Stock", False
    else:
        return cleaned.title(), False


def clean_books_dataset(
    raw_records: Union[List[Dict[str, Any]], pd.DataFrame]
) -> pd.DataFrame:
    """
    Comprehensive data cleaning and standardization pipeline for scraped books.

    Args:
        raw_records: List of scraped book dictionaries or raw Pandas DataFrame.

    Returns:
        Cleaned, deduplicated, and validated Pandas DataFrame.
    """
    if isinstance(raw_records, pd.DataFrame):
        df = raw_records.copy()
    else:
        df = pd.DataFrame(raw_records)

    if df.empty:
        logger.warning("Empty records provided to clean_books_dataset.")
        return pd.DataFrame()

    initial_count = len(df)
    logger.info(f"Starting data cleaning pipeline on {initial_count} records.")

    # 1. Standardize column names (snake_case, stripped)
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # Ensure required columns exist
    for col in ["title", "product_url", "price_raw", "star_rating", "availability_raw"]:
        if col not in df.columns:
            df[col] = None

    # 2. Clean and normalize book titles
    df["title"] = df["title"].apply(clean_text)

    # Drop records with missing or empty titles
    df = df.dropna(subset=["title"])
    df = df[df["title"].str.strip() != ""]

    # 3. Clean and validate URLs
    df["product_url"] = df["product_url"].astype(str).str.strip()
    valid_url_mask = df["product_url"].apply(is_valid_url)
    df = df[valid_url_mask]

    # 4. Remove duplicate books based on product_url (preserve first scrape)
    df = df.drop_duplicates(subset=["product_url"], keep="first")

    # 5. Clean numeric price
    if "price" not in df.columns:
        df["price"] = df["price_raw"].apply(clean_price)
    else:
        df["price"] = df["price"].apply(clean_price)
        # Fallback to price_raw if price was null
        df["price"] = df["price"].fillna(df["price_raw"].apply(clean_price))

    # Drop records where price could not be determined
    df = df.dropna(subset=["price"])

    # 6. Normalize category
    if "category" in df.columns:
        df["category"] = df["category"].apply(clean_category)
    else:
        df["category"] = "General"

    # 7. Clean availability and boolean in_stock flag
    avail_results = df["availability_raw"].apply(clean_availability)
    df["availability"] = [r[0] for r in avail_results]
    df["in_stock"] = [r[1] for r in avail_results]

    # 8. Clean star rating
    if "star_rating" in df.columns:
        df["star_rating"] = pd.to_numeric(df["star_rating"], errors="coerce")
        # Ensure ratings are clamped between 1 and 5
        df.loc[~df["star_rating"].between(1, 5), "star_rating"] = None

    # 9. Clean stock quantity
    if "stock_quantity" in df.columns:
        df["stock_quantity"] = pd.to_numeric(df["stock_quantity"], errors="coerce")
    else:
        df["stock_quantity"] = None

    # 10. Clean description
    if "description" in df.columns:
        df["description"] = df["description"].apply(clean_text)
    else:
        df["description"] = None

    # 11. Clean image URL
    if "image_url" in df.columns:
        df["image_url"] = df["image_url"].astype(str).str.strip()

    # 12. Standardize column order for presentation & storage
    ordered_cols = [
        "title",
        "category",
        "price",
        "star_rating",
        "availability",
        "in_stock",
        "stock_quantity",
        "product_url",
        "image_url",
        "description",
        "upc",
        "price_raw",
        "star_rating_raw",
        "source_url",
        "scraped_at",
    ]
    existing_cols = [c for c in ordered_cols if c in df.columns]
    extra_cols = [c for c in df.columns if c not in ordered_cols]
    df = df[existing_cols + extra_cols]

    # Reset DataFrame index
    df = df.reset_index(drop=True)

    final_count = len(df)
    logger.info(
        f"Cleaning complete: {final_count} valid records retained ({initial_count - final_count} dropped/deduplicated)."
    )
    return df
