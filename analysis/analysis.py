"""
BookScope - Data Analysis & Insights Module
Calculates KPIs, descriptive statistics, price-tier segmentation, category-wise
aggregations, rating distributions, and multi-criteria filtering on scraped book data.
"""

from typing import Dict, Any, List, Optional
import pandas as pd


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
                "median_price": 0.0,
                "min_price": 0.0,
                "max_price": 0.0,
                "avg_rating": 0.0,
                "in_stock_count": 0,
                "out_of_stock_count": 0,
                "total_stock_units": 0,
                "inventory_value": 0.0,
            }

        price_series = pd.to_numeric(self.df["price"], errors="coerce").dropna()
        rating_series = pd.to_numeric(self.df["star_rating"], errors="coerce").dropna()

        if "stock_quantity" in self.df.columns:
            stock_series = pd.to_numeric(self.df["stock_quantity"], errors="coerce").dropna()
        else:
            stock_series = pd.Series(dtype=float)

        if "in_stock" in self.df.columns:
            in_stock_mask = self.df["in_stock"].fillna(False).astype(bool)
        else:
            in_stock_mask = pd.Series([True] * len(self.df), index=self.df.index)

        # Calculate total catalog inventory value where both price & stock exist
        inv_value = 0.0
        if "stock_quantity" in self.df.columns and "price" in self.df.columns:
            p_num = pd.to_numeric(self.df["price"], errors="coerce").fillna(0.0)
            s_num = pd.to_numeric(self.df["stock_quantity"], errors="coerce").fillna(0.0)
            inv_value = round(float((p_num * s_num).sum()), 2)

        return {
            "total_books": int(len(self.df)),
            "total_categories": int(self.df["category"].nunique()) if "category" in self.df.columns else 0,
            "avg_price": round(float(price_series.mean()), 2) if not price_series.empty else 0.0,
            "median_price": round(float(price_series.median()), 2) if not price_series.empty else 0.0,
            "min_price": round(float(price_series.min()), 2) if not price_series.empty else 0.0,
            "max_price": round(float(price_series.max()), 2) if not price_series.empty else 0.0,
            "avg_rating": round(float(rating_series.mean()), 2) if not rating_series.empty else 0.0,
            "in_stock_count": int(in_stock_mask.sum()),
            "out_of_stock_count": int((~in_stock_mask).sum()),
            "total_stock_units": int(stock_series.sum()) if not stock_series.empty else 0,
            "inventory_value": inv_value,
        }

    def get_descriptive_statistics(self) -> pd.DataFrame:
        """
        Generates a descriptive statistics table (Count, Mean, Std Dev, Min, Q1, Median, Q3, Max)
        for numeric attributes: Price (£), Star Rating, and Stock Quantity.
        """
        if self.df.empty:
            return pd.DataFrame()

        metric_map = {
            "price": "Price (£)",
            "star_rating": "Star Rating (1–5)",
            "stock_quantity": "Stock Units",
        }
        rows = []
        for col, label in metric_map.items():
            if col not in self.df.columns:
                continue
            series = pd.to_numeric(self.df[col], errors="coerce").dropna()
            if series.empty:
                continue
            rows.append({
                "Metric": label,
                "Count": int(series.count()),
                "Mean": round(float(series.mean()), 2),
                "Std Dev": round(float(series.std(ddof=1)) if len(series) > 1 else 0.0, 2),
                "Min": round(float(series.min()), 2),
                "25% (Q1)": round(float(series.quantile(0.25)), 2),
                "50% (Median)": round(float(series.median()), 2),
                "75% (Q3)": round(float(series.quantile(0.75)), 2),
                "Max": round(float(series.max()), 2),
            })
        return pd.DataFrame(rows)

    def get_price_tier_summary(self) -> pd.DataFrame:
        """
        Segments books into Budget (< £20), Mid-Range (£20–£40), and Premium (> £40)
        to evaluate catalog pricing tiers.
        """
        if self.df.empty or "price" not in self.df.columns:
            return pd.DataFrame(columns=["tier", "book_count", "share_pct", "avg_price", "avg_rating"])

        work = self.df.dropna(subset=["price"]).copy()
        if work.empty:
            return pd.DataFrame(columns=["tier", "book_count", "share_pct", "avg_price", "avg_rating"])

        def _assign_tier(p: float) -> str:
            if p < 20.0:
                return "Budget (< £20)"
            elif p <= 40.0:
                return "Mid-Range (£20–£40)"
            return "Premium (> £40)"

        work["tier"] = pd.to_numeric(work["price"], errors="coerce").apply(_assign_tier)
        tier_order = ["Budget (< £20)", "Mid-Range (£20–£40)", "Premium (> £40)"]
        total = len(work)

        grouped = work.groupby("tier").agg(
            book_count=("title", "count"),
            avg_price=("price", "mean"),
            avg_rating=("star_rating", "mean"),
        ).reindex(tier_order).fillna(0).reset_index()

        grouped["book_count"] = grouped["book_count"].astype(int)
        grouped["share_pct"] = (grouped["book_count"] / total * 100).round(1) if total > 0 else 0.0
        grouped["avg_price"] = grouped["avg_price"].round(2)
        grouped["avg_rating"] = grouped["avg_rating"].round(2)
        return grouped

    def get_executive_insights(self) -> List[str]:
        """
        Generates automated, data-backed analytical insights directly from actual scraped records.
        """
        if self.df.empty:
            return []

        insights: List[str] = []
        kpis = self.get_summary_kpis()
        price_series = pd.to_numeric(self.df["price"], errors="coerce").dropna()

        if not price_series.empty:
            q1 = round(float(price_series.quantile(0.25)), 2)
            q3 = round(float(price_series.quantile(0.75)), 2)
            std_val = round(float(price_series.std(ddof=1)) if len(price_series) > 1 else 0.0, 2)
            insights.append(
                f"**Price Dispersion:** Catalog prices average **£{kpis['avg_price']:.2f}** "
                f"(median **£{kpis['median_price']:.2f}**, SD **£{std_val:.2f}**), with 50% of books "
                f"falling within the IQR of **£{q1:.2f}–£{q3:.2f}**."
            )

        tiers = self.get_price_tier_summary()
        if not tiers.empty:
            top_tier = tiers.sort_values(by="book_count", ascending=False).iloc[0]
            insights.append(
                f"**Dominant Price Tier:** **{top_tier['tier']}** represents the largest catalog segment "
                f"at **{top_tier['share_pct']}%** ({top_tier['book_count']} titles)."
            )

        cat_metrics = self.get_category_metrics()
        if not cat_metrics.empty:
            top_cat = cat_metrics.iloc[0]
            insights.append(
                f"**Genre Concentration:** **{top_cat['category']}** leads catalog supply with "
                f"**{top_cat['book_count']}** titles (avg price **£{top_cat['avg_price']:.2f}**)."
            )

        # Rating vs price comparison
        valid_rp = self.df.dropna(subset=["star_rating", "price"])
        if not valid_rp.empty:
            high_rated = valid_rp[pd.to_numeric(valid_rp["star_rating"], errors="coerce") >= 4]
            low_rated = valid_rp[pd.to_numeric(valid_rp["star_rating"], errors="coerce") <= 2]
            if not high_rated.empty and not low_rated.empty:
                high_avg = round(float(high_rated["price"].mean()), 2)
                low_avg = round(float(low_rated["price"].mean()), 2)
                diff = round(high_avg - low_avg, 2)
                direction = "more" if diff >= 0 else "less"
                insights.append(
                    f"**Price vs. Rating Signal:** High-rated books (4–5⭐, avg **£{high_avg:.2f}**) cost "
                    f"**£{abs(diff):.2f} {direction}** on average than low-rated books (1–2⭐, avg **£{low_avg:.2f}**)."
                )

        if kpis["inventory_value"] > 0:
            insights.append(
                f"**Inventory Valuation:** Across **{kpis['total_stock_units']:,}** in-stock units, "
                f"estimated total catalog retail value is **£{kpis['inventory_value']:,.2f}**."
            )

        return insights

    def get_category_metrics(self) -> pd.DataFrame:
        """
        Aggregates book counts, average price, min/max prices,
        and average ratings by category.
        """
        if self.df.empty or "category" not in self.df.columns:
            return pd.DataFrame(
                columns=["category", "book_count", "avg_price", "min_price", "max_price", "avg_rating"]
            )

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

    def get_price_distribution_by_category(self, top_n: int = 12) -> pd.DataFrame:
        """
        Returns records belonging to the top N most populated categories
        for box-plot comparison of price distributions across categories.
        """
        if self.df.empty or "category" not in self.df.columns or "price" not in self.df.columns:
            return pd.DataFrame(columns=["category", "price"])

        top_categories = (
            self.df["category"]
            .value_counts()
            .head(top_n)
            .index.tolist()
        )
        subset = self.df[self.df["category"].isin(top_categories)][["category", "price"]].dropna()
        return subset.reset_index(drop=True)

    def get_rating_distribution(self) -> pd.DataFrame:
        """
        Calculates the distribution of star ratings (1 to 5 stars).
        """
        if self.df.empty or "star_rating" not in self.df.columns:
            return pd.DataFrame(
                {"star_rating": [1, 2, 3, 4, 5], "count": [0, 0, 0, 0, 0], "percentage": [0.0, 0.0, 0.0, 0.0, 0.0]}
            )

        ratings = pd.to_numeric(self.df["star_rating"], errors="coerce")
        counts = ratings.value_counts().sort_index()

        dist_data = []
        total = len(ratings.dropna())
        for star in [1, 2, 3, 4, 5]:
            c = int(counts.get(star, 0))
            pct = round((c / total * 100), 1) if total > 0 else 0.0
            dist_data.append({"star_rating": star, "count": c, "percentage": pct})

        return pd.DataFrame(dist_data)

    def get_rating_price_summary(self) -> pd.DataFrame:
        """
        Calculates average price and book count grouped by star rating (1 to 5).
        """
        if self.df.empty or "star_rating" not in self.df.columns or "price" not in self.df.columns:
            return pd.DataFrame(columns=["star_rating", "avg_price", "book_count"])

        clean = self.df.dropna(subset=["star_rating", "price"]).copy()
        if clean.empty:
            return pd.DataFrame(columns=["star_rating", "avg_price", "book_count"])

        clean["star_rating"] = pd.to_numeric(clean["star_rating"], errors="coerce")
        grouped = clean.groupby("star_rating").agg(
            avg_price=("price", "mean"),
            book_count=("title", "count"),
        ).reset_index()
        grouped["avg_price"] = grouped["avg_price"].round(2)
        return grouped.sort_values(by="star_rating").reset_index(drop=True)

    def get_availability_distribution(self) -> pd.DataFrame:
        """
        Calculates the distribution of book availability.
        """
        if self.df.empty or "availability" not in self.df.columns:
            return pd.DataFrame(columns=["availability", "count", "percentage"])

        counts = self.df["availability"].fillna("Unknown").value_counts().reset_index()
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
        valid_ratings = self.df.dropna(subset=["star_rating"]).copy()
        mask = pd.to_numeric(valid_ratings["star_rating"], errors="coerce") <= threshold
        return valid_ratings[mask][cols].sort_values(by=["star_rating", "price"], ascending=[True, False]).reset_index(drop=True)

    def filter_books(
        self,
        search_query: Optional[str] = None,
        categories: Optional[List[str]] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        ratings: Optional[List[int]] = None,
        in_stock_only: bool = False,
        availability_filter: str = "All",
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
        if "in_stock" in filtered.columns:
            if in_stock_only or availability_filter == "In Stock":
                filtered = filtered[filtered["in_stock"] == True]
            elif availability_filter == "Out of Stock":
                filtered = filtered[filtered["in_stock"] == False]

        return filtered.reset_index(drop=True)
