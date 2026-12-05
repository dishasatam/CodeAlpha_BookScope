"""
UI & Integration Tests for BookScope Streamlit Application (app.py)
Uses Streamlit's official AppTest framework to verify all 5 navigation views,
interactive filters, charts, and dataset previews render without exceptions.
"""

import os
import unittest
from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "app.py"
)


class TestBookScopeApp(unittest.TestCase):

    def test_01_executive_dashboard_loads_cleanly(self):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        self.assertFalse(at.exception, f"Executive Dashboard raised exception: {at.exception}")
        self.assertTrue(len(at.sidebar.radio) > 0)

    def test_02_book_explorer_filters_work(self):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        at.sidebar.radio(key="nav_menu").set_value("🔍 Book Explorer").run()
        self.assertFalse(at.exception, f"Book Explorer raised exception: {at.exception}")

        # Test title search filter
        at.text_input(key="explorer_search").set_value("Attic").run()
        self.assertFalse(at.exception)

        # Test unmatched search query shows empty-state warning cleanly
        at.text_input(key="explorer_search").set_value("ZZZZ_NON_EXISTENT_BOOK_999").run()
        self.assertFalse(at.exception)
        self.assertTrue(len(at.warning) > 0)

    def test_03_visual_analytics_renders_all_tabs(self):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        at.sidebar.radio(key="nav_menu").set_value("📈 Visual Analytics").run()
        self.assertFalse(at.exception, f"Visual Analytics raised exception: {at.exception}")
        self.assertEqual(len(at.tabs), 4)

    def test_04_scraping_control_renders_cleanly(self):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        at.sidebar.radio(key="nav_menu").set_value("⚡ Web Scraper Control").run()
        self.assertFalse(at.exception, f"Scraping Control raised exception: {at.exception}")
        self.assertTrue(len(at.radio) > 0)

    def test_05_dataset_management_renders_cleanly(self):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        at.sidebar.radio(key="nav_menu").set_value("💾 Dataset & Exports").run()
        self.assertFalse(at.exception, f"Dataset Management raised exception: {at.exception}")
        self.assertEqual(len(at.tabs), 3)


if __name__ == "__main__":
    unittest.main()
