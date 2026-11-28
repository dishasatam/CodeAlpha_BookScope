"""
Unit Tests for Pagination Discovery (scraper/pagination.py)
Tests dynamic detection of page numbers, next links, and end-of-catalogue states.
"""

import unittest
from scraper.pagination import extract_pagination_info, get_next_page_url


class TestPagination(unittest.TestCase):

    def test_page_one_pagination(self):
        html = """
        <ul class="pager">
            <li class="current">Page 1 of 50</li>
            <li class="next"><a href="catalogue/page-2.html">next</a></li>
        </ul>
        """
        info = extract_pagination_info(html, "https://books.toscrape.com/")
        self.assertEqual(info["current_page"], 1)
        self.assertEqual(info["total_pages"], 50)
        self.assertTrue(info["has_next"])
        self.assertEqual(
            info["next_page_url"],
            "https://books.toscrape.com/catalogue/page-2.html"
        )

    def test_middle_page_pagination(self):
        html = """
        <ul class="pager">
            <li class="previous"><a href="page-1.html">previous</a></li>
            <li class="current">Page 2 of 50</li>
            <li class="next"><a href="page-3.html">next</a></li>
        </ul>
        """
        info = extract_pagination_info(html, "https://books.toscrape.com/catalogue/page-2.html")
        self.assertEqual(info["current_page"], 2)
        self.assertEqual(info["total_pages"], 50)
        self.assertTrue(info["has_next"])
        self.assertEqual(
            info["next_page_url"],
            "https://books.toscrape.com/catalogue/page-3.html"
        )

    def test_terminal_page_pagination(self):
        html = """
        <ul class="pager">
            <li class="previous"><a href="page-49.html">previous</a></li>
            <li class="current">Page 50 of 50</li>
        </ul>
        """
        info = extract_pagination_info(html, "https://books.toscrape.com/catalogue/page-50.html")
        self.assertEqual(info["current_page"], 50)
        self.assertEqual(info["total_pages"], 50)
        self.assertFalse(info["has_next"])
        self.assertIsNone(info["next_page_url"])

    def test_missing_pager_graceful(self):
        html = "<div>No pager here</div>"
        info = extract_pagination_info(html, "https://books.toscrape.com/")
        self.assertIsNone(info["current_page"])
        self.assertIsNone(info["total_pages"])
        self.assertFalse(info["has_next"])
        self.assertIsNone(info["next_page_url"])


if __name__ == "__main__":
    unittest.main()
