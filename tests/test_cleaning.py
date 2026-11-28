"""
Unit Tests for Data Cleaning and Validation (utils/cleaning.py, utils/validators.py)
Tests price normalization, rating validation, text unescaping, deduplication, and pipeline integrity.
"""

import unittest
import pandas as pd
from utils.cleaning import (
    clean_price,
    clean_text,
    clean_category,
    clean_availability,
    clean_books_dataset,
)
from utils.validators import is_valid_url, is_valid_price, is_valid_rating


class TestDataCleaning(unittest.TestCase):

    def test_clean_price(self):
        self.assertEqual(clean_price("£51.77"), 51.77)
        self.assertEqual(clean_price("$19.99"), 19.99)
        self.assertEqual(clean_price("€0.00"), 0.00)
        self.assertEqual(clean_price(42.5), 42.50)
        self.assertIsNone(clean_price("free"))
        self.assertIsNone(clean_price(None))

    def test_clean_text(self):
        raw = "  A   Light   in the   Attic\n\n "
        self.assertEqual(clean_text(raw), "A Light in the Attic")
        self.assertEqual(clean_text("It&#39;s an &amp; test"), "It's an & test")
        self.assertIsNone(clean_text("   "))
        self.assertIsNone(clean_text(None))

    def test_clean_category(self):
        self.assertEqual(clean_category("poetry"), "Poetry")
        self.assertEqual(clean_category("  historical fiction  "), "Historical Fiction")
        self.assertEqual(clean_category(""), "General")
        self.assertEqual(clean_category("Default"), "General")
        self.assertEqual(clean_category(None), "General")

    def test_clean_availability(self):
        status, in_stock = clean_availability("In stock")
        self.assertEqual(status, "In Stock")
        self.assertTrue(in_stock)

        status2, in_stock2 = clean_availability("In stock (22 available)")
        self.assertEqual(status2, "In Stock")
        self.assertTrue(in_stock2)

        status3, in_stock3 = clean_availability("Out of stock")
        self.assertEqual(status3, "Out of Stock")
        self.assertFalse(in_stock3)

    def test_validators(self):
        self.assertTrue(is_valid_url("https://books.toscrape.com/catalogue/test.html"))
        self.assertFalse(is_valid_url("javascript:void(0)"))
        self.assertFalse(is_valid_url(""))
        self.assertFalse(is_valid_url(None))

        self.assertTrue(is_valid_price(10.5))
        self.assertTrue(is_valid_price("10.5"))
        self.assertFalse(is_valid_price(-5))
        self.assertFalse(is_valid_price("abc"))

        self.assertTrue(is_valid_rating(3))
        self.assertFalse(is_valid_rating(0))
        self.assertFalse(is_valid_rating(6))
        self.assertFalse(is_valid_rating("invalid"))

    def test_clean_books_dataset_pipeline(self):
        # Create a sample dirty dataset
        dirty_records = [
            {
                "title": "  Book A &amp; Friends  ",
                "price_raw": "£10.50",
                "star_rating": 3,
                "availability_raw": "In stock",
                "product_url": "https://books.toscrape.com/catalogue/book-a.html",
                "category": "fiction",
            },
            # Duplicate of Book A with same product_url
            {
                "title": "Book A",
                "price_raw": "£10.50",
                "star_rating": 3,
                "availability_raw": "In stock",
                "product_url": "https://books.toscrape.com/catalogue/book-a.html",
                "category": "fiction",
            },
            # Invalid record with missing title (should be dropped)
            {
                "title": None,
                "price_raw": "£20.00",
                "product_url": "https://books.toscrape.com/catalogue/book-b.html",
            },
            # Invalid record with invalid URL (should be dropped)
            {
                "title": "Book C",
                "price_raw": "£15.00",
                "product_url": "not-a-valid-url",
            },
            # Record with invalid price (should be dropped)
            {
                "title": "Book D",
                "price_raw": "N/A",
                "product_url": "https://books.toscrape.com/catalogue/book-d.html",
            },
        ]

        cleaned_df = clean_books_dataset(dirty_records)

        # Only Book A should survive the pipeline
        self.assertEqual(len(cleaned_df), 1)
        row = cleaned_df.iloc[0]
        self.assertEqual(row["title"], "Book A & Friends")
        self.assertEqual(row["price"], 10.50)
        self.assertEqual(row["category"], "Fiction")
        self.assertTrue(row["in_stock"])
        self.assertEqual(row["star_rating"], 3)


if __name__ == "__main__":
    unittest.main()
