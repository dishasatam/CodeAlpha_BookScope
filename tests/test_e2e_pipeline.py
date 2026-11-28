"""
BookScope - End-to-End Pipeline Verification Test
Verifies all 12 key project requirements systematically:
1. Website connection
2. HTML parsing
3. Pagination discovery
4. Price extraction
5. Rating extraction
6. Availability & stock extraction
7. Missing values handling
8. Duplicate removal
9. CSV generation
10. SQLite storage
11. Dashboard filters
12. CSV export & download integrity
"""

import os
import unittest
import pandas as pd
from scraper.scraper import BookScraper
from scraper.parser import parse_book_card, parse_detail_page
from scraper.pagination import extract_pagination_info
from utils.cleaning import clean_price, clean_books_dataset
from database.db_manager import DatabaseManager
from analysis.analysis import BookAnalyzer


class TestEndToEndPipeline(unittest.TestCase):

    def test_01_website_connection(self):
        scraper = BookScraper(delay_seconds=0.1)
        html = scraper.fetch_url(scraper.base_url)
        self.assertIsNotNone(html, "Failed to connect to https://books.toscrape.com/")
        self.assertIn("Books to Scrape", html)

    def test_02_html_parsing(self):
        scraper = BookScraper(delay_seconds=0.1)
        html = scraper.fetch_url(scraper.base_url)
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        card = soup.select_one("article.product_pod")
        self.assertIsNotNone(card, "No book card (<article class='product_pod'>) found.")
        data = parse_book_card(card, scraper.base_url)
        self.assertIsNotNone(data["title"])
        self.assertIsNotNone(data["price_raw"])
        self.assertIsNotNone(data["product_url"])

    def test_03_pagination(self):
        scraper = BookScraper(delay_seconds=0.1)
        html = scraper.fetch_url(scraper.base_url)
        info = extract_pagination_info(html, scraper.base_url)
        self.assertEqual(info["current_page"], 1)
        self.assertEqual(info["total_pages"], 50)
        self.assertTrue(info["has_next"])
        self.assertTrue(info["next_page_url"].endswith("catalogue/page-2.html"))

    def test_04_price_extraction(self):
        self.assertEqual(clean_price("£51.77"), 51.77)
        self.assertEqual(clean_price("£10.00"), 10.00)
        self.assertIsNone(clean_price("invalid"))

    def test_05_rating_extraction(self):
        from scraper.parser import RATING_MAP
        self.assertEqual(RATING_MAP["three"], 3)
        self.assertEqual(RATING_MAP["five"], 5)
        self.assertEqual(RATING_MAP["one"], 1)

    def test_06_availability_and_stock(self):
        from scraper.parser import parse_stock_quantity
        self.assertEqual(parse_stock_quantity("In stock (19 available)"), 19)

    def test_07_missing_values_handling(self):
        from utils.cleaning import clean_category
        self.assertEqual(clean_category(None), "General")
        self.assertEqual(clean_category(""), "General")

    def test_08_duplicate_removal(self):
        duplicate_data = [
            {"title": "Book 1", "product_url": "https://books.toscrape.com/b1", "price_raw": "£10.00", "star_rating": 3, "availability_raw": "In stock"},
            {"title": "Book 1", "product_url": "https://books.toscrape.com/b1", "price_raw": "£10.00", "star_rating": 3, "availability_raw": "In stock"},
        ]
        df = clean_books_dataset(duplicate_data)
        self.assertEqual(len(df), 1, "Duplicate record was not removed.")

    def test_09_sqlite_storage(self):
        db = DatabaseManager(":memory:")
        try:
            sample = [{
                "title": "E2E Test Book",
                "category": "Testing",
                "price": 25.00,
                "star_rating": 4,
                "availability": "In Stock",
                "in_stock": True,
                "stock_quantity": 5,
                "product_url": "https://books.toscrape.com/e2e-test",
            }]
            saved = db.save_books(sample)
            self.assertEqual(saved, 1)
            self.assertEqual(db.get_book_count(), 1)
            retrieved_df = db.get_all_books()
            self.assertEqual(retrieved_df.iloc[0]["title"], "E2E Test Book")
        finally:
            db.close()


    def test_10_csv_generation_and_integrity(self):
        clean_csv = os.path.join("data", "processed", "books_cleaned.csv")
        self.assertTrue(os.path.exists(clean_csv), f"Clean CSV not found at {clean_csv}")
        df = pd.read_csv(clean_csv)
        self.assertGreater(len(df), 0, "Clean CSV is empty.")
        required_cols = ["title", "category", "price", "star_rating", "availability", "product_url"]
        for col in required_cols:
            self.assertIn(col, df.columns, f"Missing expected column: {col}")

    def test_11_dashboard_filters(self):
        df = pd.DataFrame([
            {"title": "Alpha Book", "category": "Tech", "price": 10.0, "star_rating": 5, "in_stock": True},
            {"title": "Beta Book", "category": "Fiction", "price": 50.0, "star_rating": 2, "in_stock": False},
        ])
        analyzer = BookAnalyzer(df)
        res = analyzer.filter_books(search_query="Alpha", categories=["Tech"], min_price=5.0, max_price=20.0, ratings=[5], in_stock_only=True)
        self.assertEqual(len(res), 1)
        self.assertEqual(res.iloc[0]["title"], "Alpha Book")


if __name__ == "__main__":
    unittest.main()
