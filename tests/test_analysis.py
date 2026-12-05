"""
Unit Tests for Data Analysis Module (analysis/analysis.py)
Tests statistical calculations, aggregations, KPIs, distributions, and multi-criteria filters.
"""

import unittest
import pandas as pd
from analysis.analysis import BookAnalyzer


class TestBookAnalyzer(unittest.TestCase):

    def setUp(self):
        self.sample_df = pd.DataFrame([
            {"title": "Python Basics", "category": "Programming", "price": 20.00, "star_rating": 5, "availability": "In Stock", "in_stock": True, "stock_quantity": 10},
            {"title": "Advanced Python", "category": "Programming", "price": 50.00, "star_rating": 4, "availability": "In Stock", "in_stock": True, "stock_quantity": 5},
            {"title": "World History", "category": "History", "price": 30.00, "star_rating": 2, "availability": "In Stock", "in_stock": True, "stock_quantity": 8},
            {"title": "Ancient Civilizations", "category": "History", "price": 10.00, "star_rating": 1, "availability": "Out of Stock", "in_stock": False, "stock_quantity": 0},
            {"title": "Poetry Collection", "category": "Poetry", "price": 15.00, "star_rating": 3, "availability": "In Stock", "in_stock": True, "stock_quantity": 12},
        ])
        self.analyzer = BookAnalyzer(self.sample_df)

    def test_summary_kpis(self):
        kpis = self.analyzer.get_summary_kpis()
        self.assertEqual(kpis["total_books"], 5)
        self.assertEqual(kpis["total_categories"], 3)
        self.assertEqual(kpis["avg_price"], 25.00)
        self.assertEqual(kpis["min_price"], 10.00)
        self.assertEqual(kpis["max_price"], 50.00)
        self.assertEqual(kpis["avg_rating"], 3.00)
        self.assertEqual(kpis["in_stock_count"], 4)
        self.assertEqual(kpis["out_of_stock_count"], 1)
        self.assertEqual(kpis["total_stock_units"], 35)

    def test_empty_dataframe_kpis(self):
        empty_analyzer = BookAnalyzer(pd.DataFrame())
        kpis = empty_analyzer.get_summary_kpis()
        self.assertEqual(kpis["total_books"], 0)
        self.assertEqual(kpis["avg_price"], 0.0)

    def test_category_metrics(self):
        metrics = self.analyzer.get_category_metrics()
        self.assertEqual(len(metrics), 3)

        prog_row = metrics[metrics["category"] == "Programming"].iloc[0]
        self.assertEqual(prog_row["book_count"], 2)
        self.assertEqual(prog_row["avg_price"], 35.00)
        self.assertEqual(prog_row["min_price"], 20.00)
        self.assertEqual(prog_row["max_price"], 50.00)

    def test_rating_distribution(self):
        dist = self.analyzer.get_rating_distribution()
        self.assertEqual(len(dist), 5)  # 1 through 5 stars
        # 5-star count should be 1
        star5 = dist[dist["star_rating"] == 5].iloc[0]
        self.assertEqual(star5["count"], 1)
        self.assertEqual(star5["percentage"], 20.0)

    def test_top_expensive_and_affordable(self):
        expensive = self.analyzer.get_top_expensive_books(top_n=2)
        self.assertEqual(expensive.iloc[0]["title"], "Advanced Python")
        self.assertEqual(expensive.iloc[0]["price"], 50.00)

        affordable = self.analyzer.get_top_affordable_books(top_n=2)
        self.assertEqual(affordable.iloc[0]["title"], "Ancient Civilizations")
        self.assertEqual(affordable.iloc[0]["price"], 10.00)

    def test_low_rated_books(self):
        low_rated = self.analyzer.get_low_rated_books(threshold=2)
        self.assertEqual(len(low_rated), 2)  # World History (2), Ancient Civilizations (1)
        titles = list(low_rated["title"])
        self.assertIn("World History", titles)
        self.assertIn("Ancient Civilizations", titles)

    def test_filter_books(self):
        # Filter by search
        search_res = self.analyzer.filter_books(search_query="Python")
        self.assertEqual(len(search_res), 2)

        # Filter by category
        cat_res = self.analyzer.filter_books(categories=["History"])
        self.assertEqual(len(cat_res), 2)

        # Filter by price range
        price_res = self.analyzer.filter_books(min_price=25.0, max_price=55.0)
        self.assertEqual(len(price_res), 2)  # Advanced Python (50) and World History (30)

        # Filter by rating
        rating_res = self.analyzer.filter_books(ratings=[5])
        self.assertEqual(len(rating_res), 1)

        # Filter in-stock only
        stock_res = self.analyzer.filter_books(in_stock_only=True)
        self.assertEqual(len(stock_res), 4)

        # Filter out-of-stock via availability_filter
        out_res = self.analyzer.filter_books(availability_filter="Out of Stock")
        self.assertEqual(len(out_res), 1)
        self.assertEqual(out_res.iloc[0]["title"], "Ancient Civilizations")

    def test_price_distribution_and_rating_summary(self):
        box_df = self.analyzer.get_price_distribution_by_category(top_n=2)
        self.assertFalse(box_df.empty)
        self.assertEqual(set(box_df.columns), {"category", "price"})

        rp = self.analyzer.get_rating_price_summary()
        self.assertEqual(len(rp), 5)
        self.assertIn("avg_price", rp.columns)

    def test_descriptive_stats_tiers_and_insights(self):
        desc = self.analyzer.get_descriptive_statistics()
        self.assertFalse(desc.empty)
        self.assertIn("50% (Median)", desc.columns)

        tiers = self.analyzer.get_price_tier_summary()
        self.assertEqual(len(tiers), 3)
        self.assertEqual(tiers["book_count"].sum(), 5)

        insights = self.analyzer.get_executive_insights()
        self.assertGreater(len(insights), 0)


if __name__ == "__main__":
    unittest.main()
