"""
Unit Tests for SQLite Database Manager (database/db_manager.py)
Tests schema initialization, upsert idempotency, query operations, and CSV export.
"""

import os
import tempfile
import unittest
import pandas as pd
from database.db_manager import DatabaseManager


class TestDatabaseManager(unittest.TestCase):

    def setUp(self):
        # Use an in-memory SQLite database for test isolation
        self.db = DatabaseManager(db_path=":memory:")

    def tearDown(self):
        self.db.close()


    def test_init_db(self):
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            self.assertIn("books", tables)
            self.assertIn("scraping_runs", tables)

    def test_save_and_retrieve_books(self):
        sample_records = [
            {
                "title": "Clean Code",
                "category": "Technology",
                "price": 35.50,
                "star_rating": 5,
                "availability": "In Stock",
                "in_stock": True,
                "stock_quantity": 15,
                "product_url": "https://books.toscrape.com/catalogue/clean-code.html",
                "image_url": "https://books.toscrape.com/media/clean.jpg",
                "description": "A handbook of agile software craftsmanship.",
                "upc": "cc123456",
                "price_raw": "£35.50",
                "star_rating_raw": "Five",
                "source_url": "https://books.toscrape.com/",
                "scraped_at": "2026-11-28T00:00:00Z",
            },
            {
                "title": "Design Patterns",
                "category": "Technology",
                "price": 45.00,
                "star_rating": 4,
                "availability": "In Stock",
                "in_stock": True,
                "stock_quantity": 8,
                "product_url": "https://books.toscrape.com/catalogue/design-patterns.html",
                "image_url": "https://books.toscrape.com/media/dp.jpg",
                "description": "Elements of reusable object-oriented software.",
                "upc": "dp654321",
                "price_raw": "£45.00",
                "star_rating_raw": "Four",
                "source_url": "https://books.toscrape.com/",
                "scraped_at": "2026-11-28T00:00:00Z",
            }
        ]

        # Insert records
        count = self.db.save_books(sample_records)
        self.assertEqual(count, 2)
        self.assertEqual(self.db.get_book_count(), 2)
        self.assertEqual(self.db.get_categories_count(), 1)

        # Retrieve back as DataFrame
        df = self.db.get_all_books()
        self.assertEqual(len(df), 2)
        self.assertIn("Clean Code", df["title"].values)
        self.assertIn("Design Patterns", df["title"].values)

    def test_upsert_idempotency(self):
        # Insert initial record
        record = [{
            "title": "The Pragmatic Programmer",
            "category": "Technology",
            "price": 40.00,
            "star_rating": 4,
            "availability": "In Stock",
            "in_stock": True,
            "stock_quantity": 10,
            "product_url": "https://books.toscrape.com/catalogue/pragmatic.html",
        }]
        self.db.save_books(record)
        self.assertEqual(self.db.get_book_count(), 1)

        # Re-insert same product_url with updated price
        updated_record = [{
            "title": "The Pragmatic Programmer (20th Anniversary)",
            "category": "Technology",
            "price": 44.99,
            "star_rating": 5,
            "availability": "In Stock",
            "in_stock": True,
            "stock_quantity": 5,
            "product_url": "https://books.toscrape.com/catalogue/pragmatic.html",
        }]
        self.db.save_books(updated_record)

        # Total count must still be 1 (not duplicated)
        self.assertEqual(self.db.get_book_count(), 1)
        df = self.db.get_all_books()
        self.assertEqual(df.iloc[0]["price"], 44.99)
        self.assertEqual(df.iloc[0]["star_rating"], 5)
        self.assertEqual(df.iloc[0]["title"], "The Pragmatic Programmer (20th Anniversary)")

    def test_log_scraping_run(self):
        run_id = self.db.log_scraping_run(
            pages_scraped=5,
            books_scraped=100,
            duration_seconds=12.4,
            status="SUCCESS",
            details="Scraped first 5 pages"
        )
        self.assertGreater(run_id, 0)

        last_run = self.db.get_last_run()
        self.assertIsNotNone(last_run)
        self.assertEqual(last_run["pages_scraped"], 5)
        self.assertEqual(last_run["books_scraped"], 100)
        self.assertEqual(last_run["status"], "SUCCESS")

    def test_export_to_csv(self):
        record = [{
            "title": "Test Book",
            "category": "Test",
            "price": 9.99,
            "star_rating": 5,
            "product_url": "https://books.toscrape.com/catalogue/test.html",
        }]
        self.db.save_books(record)

        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            exported_path = self.db.export_to_csv(tmp_path)
            self.assertTrue(os.path.exists(exported_path))
            df = pd.read_csv(exported_path)
            self.assertEqual(len(df), 1)
            self.assertEqual(df.iloc[0]["title"], "Test Book")
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


if __name__ == "__main__":
    unittest.main()
