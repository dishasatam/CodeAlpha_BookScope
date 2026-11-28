"""
Unit Tests for BookScope HTML Parser (scraper/parser.py)
Tests extraction of titles, prices, ratings, availability, categories, and stock numbers.
"""

import unittest
from bs4 import BeautifulSoup
from scraper.parser import (
    parse_star_rating,
    parse_stock_quantity,
    parse_book_card,
    parse_detail_page,
    parse_catalogue_page,
)


class TestHTMLParser(unittest.TestCase):

    def test_parse_star_rating(self):
        # Test valid rating elements
        soup = BeautifulSoup('<p class="star-rating Three"></p>', "html.parser")
        self.assertEqual(parse_star_rating(soup.p), 3)

        soup_five = BeautifulSoup('<p class="star-rating Five"></p>', "html.parser")
        self.assertEqual(parse_star_rating(soup_five.p), 5)

        soup_one = BeautifulSoup('<p class="star-rating One"></p>', "html.parser")
        self.assertEqual(parse_star_rating(soup_one.p), 1)

        # Test invalid or missing rating element
        soup_none = BeautifulSoup('<p class="other-class"></p>', "html.parser")
        self.assertIsNone(parse_star_rating(soup_none.p))
        self.assertIsNone(parse_star_rating(None))

    def test_parse_stock_quantity(self):
        self.assertEqual(parse_stock_quantity("In stock (22 available)"), 22)
        self.assertEqual(parse_stock_quantity("In stock (1 available)"), 1)
        self.assertEqual(parse_stock_quantity("In stock (100 available)"), 100)
        self.assertIsNone(parse_stock_quantity("In stock"))
        self.assertIsNone(parse_stock_quantity("Out of stock"))
        self.assertIsNone(parse_stock_quantity(None))

    def test_parse_book_card(self):
        sample_pod_html = """
        <article class="product_pod">
            <div class="image_container">
                <a href="catalogue/a-light-in-the-attic_1000/index.html">
                    <img src="media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg" alt="A Light in the Attic" class="thumbnail">
                </a>
            </div>
            <p class="star-rating Three">
                <i class="icon-star"></i>
            </p>
            <h3><a href="catalogue/a-light-in-the-attic_1000/index.html" title="A Light in the Attic">A Light in the ...</a></h3>
            <div class="product_price">
                <p class="price_color">£51.77</p>
                <p class="instock availability">
                    <i class="icon-ok"></i>
                    In stock
                </p>
            </div>
        </article>
        """
        soup = BeautifulSoup(sample_pod_html, "html.parser")
        card = soup.select_one("article.product_pod")
        result = parse_book_card(card, "https://books.toscrape.com/")

        self.assertEqual(result["title"], "A Light in the Attic")
        self.assertEqual(result["price_raw"], "£51.77")
        self.assertEqual(result["star_rating_raw"], "Three")
        self.assertEqual(result["star_rating"], 3)
        self.assertEqual(result["availability_raw"], "In stock")
        self.assertEqual(
            result["product_url"],
            "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
        )
        self.assertEqual(
            result["image_url"],
            "https://books.toscrape.com/media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg"
        )

    def test_parse_detail_page(self):
        sample_detail_html = """
        <html>
            <ul class="breadcrumb">
                <li><a href="../../index.html">Home</a></li>
                <li><a href="../category/books_1/index.html">Books</a></li>
                <li><a href="../category/books/poetry_23/index.html">Poetry</a></li>
                <li class="active">A Light in the Attic</li>
            </ul>
            <div id="product_description" class="sub-header">
                <h2>Product Description</h2>
            </div>
            <p>A classic collection of poetry and drawings from Shel Silverstein.</p>
            <table class="table table-striped">
                <tr><th>UPC</th><td>a897fe39b1053632</td></tr>
                <tr><th>Availability</th><td>In stock (22 available)</td></tr>
            </table>
        </html>
        """
        result = parse_detail_page(sample_detail_html, "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html")
        self.assertEqual(result["category"], "Poetry")
        self.assertEqual(result["upc"], "a897fe39b1053632")
        self.assertEqual(result["stock_quantity"], 22)
        self.assertEqual(result["description"], "A classic collection of poetry and drawings from Shel Silverstein.")

    def test_malformed_card_graceful_handling(self):
        empty_soup = BeautifulSoup("<article class='product_pod'></article>", "html.parser")
        card = empty_soup.select_one("article.product_pod")
        result = parse_book_card(card, "https://books.toscrape.com/")
        self.assertIsNone(result["title"])
        self.assertIsNone(result["price_raw"])
        self.assertIsNone(result["star_rating"])


if __name__ == "__main__":
    unittest.main()
