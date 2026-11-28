"""
BookScope - Data Analysis & Insights Module
Calculates KPIs, category-wise aggregations, rating distributions,
price analytics, and multi-criteria filtering on scraped book data.
"""

from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np


class BookAnalyzer:
    """
    Computes statistical summaries, aggregations, distributions,
    and filtered subsets from the books dataset.
    """

    def __init__(self, df: pd.DataFrame):
        self.df = df.copy() if df is not None and not df.empty else pd.DataFrame()

    def get_summary_kpis(self) -> Dict[str, Any]:
        """
        Calculates high-level key performance indicators (KPIs).
        """
        if self.df.empty:
            return {
                "total_books": 0,
                "total_categories": 0,
                "avg_price": 0.0,
                "min_price": 0.0,
                "max_price": 0.0,
                "avg_rating": 0.0,
                "in_stock_count": 0,
                "out_of_stock_count": 0,
                "total_stock_units": 0,
            }

        price_series = pd.to_numeric(self.df["price"], errors="coerce").dropna()
        rating_series = pd.to_numeric(self.df["star_rating"], errors="coerce").dropna()
        stock_series = pd.to_numeric(self.df.get("stock_quantity", pd.Series([])), errors="coerce").dropna()

        in_stock_mask = self.df.get("in_stock", pd.Series([True] * len(self.df)))

        return {
            "total_books": int(len(self.df)),
            "total_categories": int(self.df["category"].nunique()) if "category" in self.df.columns else 0,
            "avg_price": round(float(price_series.mean()), 2) if not price_series.empty else 0.0,
            "min_price": round(float(price_series.min()), 2) if not price_series.empty else 0.0,
            "max_price": round(float(price_series.max()), 2) if not price_series.empty else 0.0,
            "avg_rating": round(float(rating_series.mean()), 2) if not rating_series.empty else 0.0,
            "in_stock_count": int(in_stock_mask.sum()) if hasattr(in_stock_mask, "sum") else len(self.df),
            "out_of_stock_count": int((~in_stock_mask).sum()) if hasattr(in_stock_mask, "sum") else 0,
            "total_stock_units": int(stock_series.sum()) if not stock_series.empty else 0,
        }

    def get_category_metrics(self) -> pd.DataFrame:
        """
        Aggregates book counts, average price, min/max prices,
        and average ratings by category.
        """
        if self.df.empty or "category" not in self.df.columns:
            return pd.DataFrame(columns=["category", "book_count", "avg_price", "min_price", "max_price", "avg_rating"])

        grouped = self.df.groupby("category").agg(
            book_count=("title", "count"),
            avg_price=("price", "mean"),
            min_price=("price", "min"),
            max_price=("price", "max"),
            avg_rating=("star_rating", "mean"),
        ).reset_index()

        grouped["avg_price"] = grouped["avg_price"].round(2)
        grouped["min_price"] = grouped["min_price"].round(2)
        grouped["max_price"] = grouped["max_price"].round(2)
        grouped["avg_rating"] = grouped["avg_rating"].round(2)

        return grouped.sort_values(by="book_count", ascending=False).reset_index(drop=True)

    def get_rating_distribution(self) -> pd.DataFrame:
        """
        Calculates the distribution of star ratings (1 to 5 stars).
        """
        if self.df.empty or "star_rating" not in self.df.columns:
            return pd.DataFrame({"star_rating": [1, 2, 3, 4, 5], "count": [0, 0, 0, 0, 0], "percentage": [0, 0, 0, 0, 0]})

        ratings = pd.to_numeric(self.df["star_rating"], errors="coerce")
        counts = ratings.value_counts().sort_index()

        # Ensure all 1..5 stars appear even if count is 0
        dist_data = []
        total = len(ratings.dropna())
        for star in [1, 2, 3, 4, 5]:
            c = int(counts.get(star, 0))
            pct = round((c / total * 100), 1) if total > 0 else 0.0
            dist_data.append({"star_rating": star, "count": c, "percentage": pct})

        return pd.DataFrame(dist_data)

    def get_availability_distribution(self) -> pd.DataFrame:
        """
        Calculates the distribution of book availability.
        """
        if self.df.empty or "availability" not in self.df.columns:
            return pd.DataFrame(columns=["availability", "count", "percentage"])

        counts = self.df["availability"].value_counts().reset_index()
        counts.columns = ["availability", "count"]
        total = counts["count"].sum()
        counts["percentage"] = (counts["count"] / total * 100).round(1) if total > 0 else 0.0
        return counts

    def get_top_expensive_books(self, top_n: int = 10) -> pd.DataFrame:
        """
        Returns the top N highest-priced books.
        """
        if self.df.empty or "price" not in self.df.columns:
            return pd.DataFrame()
        cols = [c for c in ["title", "category", "price", "star_rating", "availability", "stock_quantity"] if c in self.df.columns]
        return self.df.sort_values(by="price", ascending=False)[cols].head(top_n).reset_index(drop=True)

    def get_top_affordable_books(self, top_n: int = 10) -> pd.DataFrame:
        """
        Returns the top N lowest-priced books.
        """
        if self.df.empty or "price" not in self.df.columns:
            return pd.DataFrame()
        cols = [c for c in ["title", "category", "price", "star_rating", "availability", "stock_quantity"] if c in self.df.columns]
        return self.df.sort_values(by="price", ascending=True)[cols].head(top_n).reset_index(drop=True)

    def get_low_rated_books(self, threshold: int = 2) -> pd.DataFrame:
        """
        Returns books with ratings less than or equal to the threshold (e.g., <= 2 stars).
        """
        if self.df.empty or "star_rating" not in self.df.columns:
            return pd.DataFrame()
        cols = [c for c in ["title", "category", "price", "star_rating", "availability"] if c in self.df.columns]
        mask = self.df["star_rating"] <= threshold
        return self.df[mask][cols].sort_values(by="star_rating", ascending=True).reset_index(drop=True)

    def filter_books(
        self,
        search_query: Optional[str] = None,
        categories: Optional[List[str]] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        ratings: Optional[List[int]] = None,
        in_stock_only: bool = False
    ) -> pd.DataFrame:
        """
        Multi-criteria filtering engine for interactive search and drill-down.
        """
        if self.df.empty:
            return pd.DataFrame()

        filtered = self.df.copy()

        # Text search on title
        if search_query and search_query.strip():
            filtered = filtered[filtered["title"].str.contains(search_query.strip(), case=False, na=False)]

        # Category filter
        if categories and len(categories) > 0:
            filtered = filtered[filtered["category"].isin(categories)]

        # Price range filter
        if min_price is not None:
            filtered = filtered[filtered["price"] >= min_price]
        if max_price is not None:
            filtered = filtered[filtered["price"] <= max_price]

        # Ratings filter
        if ratings and len(ratings) > 0:
            filtered = filtered[filtered["star_rating"].isin(ratings)]

        # Availability filter
        if in_stock_only and "in_stock" in filtered.columns:
            filtered = filtered[filtered["in_stock"] == True]

        return filtered.reset_index(drop=True)
