"""
BookScope - Book Data Scraping & Intelligence Dashboard
A modern, interactive Streamlit analytics application.
"""

import os
import json
import time
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from database.db_manager import DatabaseManager
from analysis.analysis import BookAnalyzer
from scraper.scraper import BookScraper
from utils.cleaning import clean_books_dataset

# ---------------------------------------------------------
# Page Configuration & Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="BookScope | Book Intelligence Dashboard",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for polished, modern typography and KPI cards
st.markdown("""
<style>
    /* Global polish */
    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    
    /* KPI Card styling */
    .kpi-card {
        background: linear-gradient(135deg, #f8fafc 0%, #edf2f7 100%);
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 1.1rem 1.25rem;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    .kpi-title {
        font-size: 0.825rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #64748b;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.75rem;
        color: #94a3b8;
        margin-top: 0.25rem;
    }
    
    /* Badge tag */
    .badge-chip {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .badge-success { background-color: #dcfce7; color: #166534; }
    .badge-info { background-color: #e0f2fe; color: #075985; }

    /* Clean table headers */
    thead tr th:first-child {display:none}
    tbody th {display:none}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# State & Database Initialization
# ---------------------------------------------------------
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "books.db")
RAW_CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "raw", "books_raw.csv")
CLEAN_CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "processed", "books_cleaned.csv")

@st.cache_resource
def get_db_manager():
    return DatabaseManager(DB_PATH)

db = get_db_manager()

def load_data() -> pd.DataFrame:
    """Loads all records from SQLite database."""
    return db.get_all_books()


# Initialize session state flags
if "is_scraping" not in st.session_state:
    st.session_state["is_scraping"] = False


# ---------------------------------------------------------
# Sidebar Navigation & Status
# ---------------------------------------------------------
st.sidebar.markdown("""
<div style="text-align: left; padding: 0.5rem 0 1rem 0;">
    <h2 style="margin: 0; color: #0f172a; font-weight: 800; display: flex; align-items: center; gap: 8px;">
        <span>📚</span> BookScope
    </h2>
    <p style="margin: 0; font-size: 0.8rem; color: #64748b;">
        Web Scraping & Intelligence Dashboard
    </p>
</div>
""", unsafe_allow_html=True)

nav_selection = st.sidebar.radio(
    "Navigation Menu",
    [
        "📊 Overview & KPIs",
        "🔍 Book Explorer",
        "📈 Visual Analytics",
        "⚡ Scraping Control",
        "💾 Dataset Management",
    ],
    index=0
)

st.sidebar.markdown("---")

# Database Status Pill in Sidebar
total_in_db = db.get_book_count()
last_run = db.get_last_run()

st.sidebar.markdown("### 🗄️ Database Status")
st.sidebar.markdown(f"""
- **Stored Books:** `{total_in_db}`
- **Categories:** `{db.get_categories_count()}`
- **Storage:** `SQLite (data/books.db)`
""")

if last_run:
    last_time = last_run.get("created_at", "Unknown")
    st.sidebar.caption(f"Last Scraped: {last_time}")
else:
    st.sidebar.caption("No scrape logged yet.")

st.sidebar.markdown("---")
st.sidebar.caption("CodeAlpha Data Analytics Internship • Task 1")


# ---------------------------------------------------------
# Load Data & Analyzer
# ---------------------------------------------------------
df = load_data()
analyzer = BookAnalyzer(df)


# ---------------------------------------------------------
# VIEW 1: Overview & KPIs
# ---------------------------------------------------------
if nav_selection == "📊 Overview & KPIs":
    st.markdown("## 📊 Executive Overview & Key Performance Indicators")
    st.markdown("Summary metrics aggregated from current database records collected from **Books to Scrape**.")

    if df.empty:
        st.warning("⚠️ No books in the database yet. Head over to **⚡ Scraping Control** to collect data!")
    else:
        kpis = analyzer.get_summary_kpis()

        # Row 1: KPI Cards
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-title">Total Books Scraped</div>
                <div class="kpi-value">{kpis['total_books']:,}</div>
                <div class="kpi-sub">Verified unique catalog entries</div>
            </div>
            """, unsafe_allow_html=True)

        with c2:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-title">Total Categories</div>
                <div class="kpi-value">{kpis['total_categories']}</div>
                <div class="kpi-sub">Distinct book genres</div>
            </div>
            """, unsafe_allow_html=True)

        with c3:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-title">Average Book Price</div>
                <div class="kpi-value">£{kpis['avg_price']:.2f}</div>
                <div class="kpi-sub">Min: £{kpis['min_price']:.2f} | Max: £{kpis['max_price']:.2f}</div>
            </div>
            """, unsafe_allow_html=True)

        with c4:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-title">Average Rating</div>
                <div class="kpi-value">⭐ {kpis['avg_rating']:.2f} / 5.0</div>
                <div class="kpi-sub">{kpis['in_stock_count']} in stock ({kpis['total_stock_units']} units)</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Quick Preview Cards
        col_left, col_right = st.columns([1.2, 1])

        with col_left:
            st.markdown("### 🏆 Top 5 Categories by Book Count")
            cat_metrics = analyzer.get_category_metrics().head(5)
            if not cat_metrics.empty:
                fig_cat = px.bar(
                    cat_metrics,
                    x="book_count",
                    y="category",
                    orientation="h",
                    text="book_count",
                    labels={"book_count": "Number of Books", "category": "Genre"},
                    color="avg_price",
                    color_continuous_scale="Blues",
                )
                fig_cat.update_layout(
                    margin=dict(l=0, r=20, t=10, b=20),
                    yaxis=dict(autorange="reversed"),
                    height=280,
                    template="plotly_white",
                    coloraxis_colorbar=dict(title="Avg Price (£)"),
                )
                st.plotly_chart(fig_cat, use_container_width=True)

        with col_right:
            st.markdown("### ⭐ Star Rating Breakdown")
            rating_df = analyzer.get_rating_distribution()
            fig_stars = px.pie(
                rating_df,
                names=[f"{r} Stars" for r in rating_df["star_rating"]],
                values="count",
                hole=0.45,
                color_discrete_sequence=["#e2e8f0", "#93c5fd", "#60a5fa", "#3b82f6", "#1d4ed8"],
            )
            fig_stars.update_layout(
                margin=dict(l=0, r=0, t=10, b=20),
                height=280,
                template="plotly_white",
            )
            st.plotly_chart(fig_stars, use_container_width=True)

        # Highlighting Price Extremes
        st.markdown("### 💎 Price Extremes at a Glance")
        c_exp, c_aff = st.columns(2)
        with c_exp:
            st.markdown("##### 🔺 Top 3 Most Expensive Books")
            st.dataframe(
                analyzer.get_top_expensive_books(3)[["title", "category", "price", "star_rating"]],
                use_container_width=True,
                hide_index=True,
            )
        with c_aff:
            st.markdown("##### 🔻 Top 3 Most Affordable Books")
            st.dataframe(
                analyzer.get_top_affordable_books(3)[["title", "category", "price", "star_rating"]],
                use_container_width=True,
                hide_index=True,
            )


# ---------------------------------------------------------
# VIEW 2: Book Explorer
# ---------------------------------------------------------
elif nav_selection == "🔍 Book Explorer":
    st.markdown("## 🔍 Interactive Book Explorer")
    st.markdown("Search, filter, and drill into individual book listings across multiple attributes.")

    if df.empty:
        st.info("No books found. Please run a scrape from the Scraping Control tab first.")
    else:
        # Search & Filter Controls in expandable section
        with st.expander("🛠️ Filter & Search Controls", expanded=True):
            f_col1, f_col2, f_col3 = st.columns([1.5, 1, 1])

            with f_col1:
                search_q = st.text_input("Search by Book Title", placeholder="e.g., Attic, History, Light...")

            with f_col2:
                all_cats = sorted(df["category"].dropna().unique().tolist())
                selected_cats = st.multiselect("Filter by Category", all_cats, default=[])

            with f_col3:
                selected_ratings = st.multiselect("Star Rating", [1, 2, 3, 4, 5], default=[])

            f_col4, f_col5 = st.columns([2, 1])
            with f_col4:
                min_p = float(df["price"].min()) if not df.empty else 0.0
                max_p = float(df["price"].max()) if not df.empty else 100.0
                price_range = st.slider("Price Range (£)", min_value=min_p, max_value=max_p, value=(min_p, max_p))

            with f_col5:
                in_stock_only = st.checkbox("In Stock Only", value=False)

        # Apply Filters
        filtered_df = analyzer.filter_books(
            search_query=search_q,
            categories=selected_cats if selected_cats else None,
            min_price=price_range[0],
            max_price=price_range[1],
            ratings=selected_ratings if selected_ratings else None,
            in_stock_only=in_stock_only,
        )

        st.markdown(f"**Found `{len(filtered_df)}` books matching your criteria:**")

        # Table Display
        display_cols = [c for c in ["title", "category", "price", "star_rating", "availability", "stock_quantity", "upc", "product_url"] if c in filtered_df.columns]
        st.dataframe(
            filtered_df[display_cols],
            use_container_width=True,
            hide_index=True,
            column_config={
                "price": st.column_config.NumberColumn("Price (£)", format="£%.2f"),
                "star_rating": st.column_config.NumberColumn("Rating", format="%d ⭐"),
                "product_url": st.column_config.LinkColumn("Product Link", display_text="View on Site"),
            }
        )

        # Detail Inspection
        if not filtered_df.empty:
            st.markdown("### 📖 Detailed Book Inspection")
            selected_title = st.selectbox("Select a book to inspect full synopsis & metadata:", filtered_df["title"].tolist())
            book_row = filtered_df[filtered_df["title"] == selected_title].iloc[0]

            det_col1, det_col2 = st.columns([1, 2.5])
            with det_col1:
                img_url = book_row.get("image_url")
                if img_url and isinstance(img_url, str) and img_url.startswith("http"):
                    st.image(img_url, caption=book_row["title"], use_container_width=True)
                else:
                    st.info("No cover image available")

            with det_col2:
                st.subheader(book_row["title"])
                st.markdown(f"**Category:** `{book_row.get('category', 'General')}` &nbsp;|&nbsp; **Price:** `£{book_row.get('price', 0.0):.2f}` &nbsp;|&nbsp; **Rating:** `{'⭐' * int(book_row.get('star_rating', 0) or 0)}`")
                st.markdown(f"**Availability:** `{book_row.get('availability', 'In Stock')}` ({book_row.get('stock_quantity', 'N/A')} copies in stock)")
                st.markdown(f"**UPC:** `{book_row.get('upc', 'N/A')}`")
                st.markdown("**Product Description:**")
                st.write(book_row.get("description") or "No description provided.")


# ---------------------------------------------------------
# VIEW 3: Visual Analytics
# ---------------------------------------------------------
elif nav_selection == "📈 Visual Analytics":
    st.markdown("## 📈 Interactive Visual Analytics")
    st.markdown("Explore distribution patterns, price dynamics, and genre correlations powered by Plotly.")

    if df.empty:
        st.info("No books available for visualization. Head to **⚡ Scraping Control** to scrape data.")
    else:
        v_tab1, v_tab2, v_tab3 = st.tabs(["📊 Category & Price Analytics", "⭐ Ratings & Availability", "💎 Top & Bottom Ranked"])

        with v_tab1:
            col_v1, col_v2 = st.columns(2)

            with col_v1:
                st.markdown("#### Category-Wise Book Counts")
                cat_metrics = analyzer.get_category_metrics()
                fig_cat_count = px.bar(
                    cat_metrics,
                    x="category",
                    y="book_count",
                    labels={"category": "Category", "book_count": "Book Count"},
                    color="book_count",
                    color_continuous_scale="Teal",
                )
                fig_cat_count.update_layout(template="plotly_white", height=380, xaxis_tickangle=-45)
                st.plotly_chart(fig_cat_count, use_container_width=True)

            with col_v2:
                st.markdown("#### Category-Wise Average Prices (£)")
                fig_cat_price = px.bar(
                    cat_metrics.sort_values(by="avg_price", ascending=False),
                    x="category",
                    y="avg_price",
                    labels={"category": "Category", "avg_price": "Avg Price (£)"},
                    color="avg_price",
                    color_continuous_scale="Purples",
                )
                fig_cat_price.update_layout(template="plotly_white", height=380, xaxis_tickangle=-45)
                st.plotly_chart(fig_cat_price, use_container_width=True)

            st.markdown("#### Overall Price Distribution Histogram")
            fig_hist = px.histogram(
                df,
                x="price",
                nbins=25,
                marginal="box",
                labels={"price": "Price (£)"},
                color_discrete_sequence=["#0284c7"],
            )
            fig_hist.update_layout(template="plotly_white", height=350)
            st.plotly_chart(fig_hist, use_container_width=True)

        with v_tab2:
            col_r1, col_r2 = st.columns(2)

            with col_r1:
                st.markdown("#### Star Rating Distribution")
                rating_dist = analyzer.get_rating_distribution()
                fig_rating_bar = px.bar(
                    rating_dist,
                    x="star_rating",
                    y="count",
                    text="count",
                    labels={"star_rating": "Stars (1 - 5)", "count": "Book Count"},
                    color="star_rating",
                    color_continuous_scale="YlOrBr",
                )
                fig_rating_bar.update_layout(template="plotly_white", height=380)
                st.plotly_chart(fig_rating_bar, use_container_width=True)

            with col_r2:
                st.markdown("#### Inventory Availability Split")
                avail_dist = analyzer.get_availability_distribution()
                fig_avail_pie = px.pie(
                    avail_dist,
                    names="availability",
                    values="count",
                    hole=0.4,
                    color_discrete_sequence=["#10b981", "#ef4444"],
                )
                fig_avail_pie.update_layout(template="plotly_white", height=380)
                st.plotly_chart(fig_avail_pie, use_container_width=True)

        with v_tab3:
            col_t1, col_t2 = st.columns(2)

            with col_t1:
                st.markdown("#### Top 10 Most Expensive Books")
                top_exp = analyzer.get_top_expensive_books(10)
                fig_top_exp = px.bar(
                    top_exp,
                    x="price",
                    y="title",
                    orientation="h",
                    labels={"price": "Price (£)", "title": "Book Title"},
                    color="price",
                    color_continuous_scale="Reds",
                )
                fig_top_exp.update_layout(
                    template="plotly_white",
                    height=450,
                    yaxis=dict(autorange="reversed")
                )
                st.plotly_chart(fig_top_exp, use_container_width=True)

            with col_t2:
                st.markdown("#### Top 10 Most Affordable Books")
                top_aff = analyzer.get_top_affordable_books(10)
                fig_top_aff = px.bar(
                    top_aff,
                    x="price",
                    y="title",
                    orientation="h",
                    labels={"price": "Price (£)", "title": "Book Title"},
                    color="price",
                    color_continuous_scale="Greens",
                )
                fig_top_aff.update_layout(
                    template="plotly_white",
                    height=450,
                    yaxis=dict(autorange="reversed")
                )
                st.plotly_chart(fig_top_aff, use_container_width=True)


# ---------------------------------------------------------
# VIEW 4: Scraping Control
# ---------------------------------------------------------
elif nav_selection == "⚡ Scraping Control":
    st.markdown("## ⚡ Web Scraping Control Center")
    st.markdown("Configure and trigger dynamic data collection directly from [Books to Scrape](https://books.toscrape.com/).")

    # Guard against accidental multiple runs
    if st.session_state["is_scraping"]:
        st.warning("⏳ A scraping job is currently in progress. Please wait for it to complete.")
    else:
        with st.form("scrape_config_form"):
            st.markdown("### ⚙️ Scraping Scope Configuration")

            scope_choice = st.radio(
                "Select Scrape Scope:",
                [
                    "Quick Test (1 page • 20 books)",
                    "Sample Batch (3 pages • 60 books)",
                    "Medium Batch (5 pages • 100 books)",
                    "Full Catalogue Scrape (All available pages)",
                ],
                index=0
            )

            fetch_details = st.checkbox(
                "Fetch Book Detail Pages (Retrieves Category, Description, Exact Stock, and UPC)",
                value=True,
                help="Recommended. Inspects each individual book page for rich analytics."
            )

            rate_delay = st.slider(
                "Polite Request Delay (seconds between requests)",
                min_value=0.1,
                max_value=1.5,
                value=0.2,
                step=0.1,
                help="Maintains respectful intervals to ensure server stability."
            )

            start_btn = st.form_submit_button("🚀 Start Web Scraper", use_container_width=True)

        if start_btn:
            # Map choice to max_pages
            if "1 page" in scope_choice:
                pages_limit = 1
            elif "3 pages" in scope_choice:
                pages_limit = 3
            elif "5 pages" in scope_choice:
                pages_limit = 5
            else:
                pages_limit = None  # Full catalogue

            st.session_state["is_scraping"] = True

            # Progress UI elements
            progress_bar = st.progress(0.0)
            status_box = st.empty()
            metric_cols = st.columns(3)
            p_metric = metric_cols[0].empty()
            b_metric = metric_cols[1].empty()
            t_metric = metric_cols[2].empty()

            def update_progress(current_page: int, total_pages: int, book_count: int, msg: str):
                pct = min(1.0, current_page / max(1, total_pages if pages_limit is None else pages_limit))
                progress_bar.progress(pct)
                status_box.info(f"🔄 {msg}")
                p_metric.metric("Page Progress", f"{current_page} / {pages_limit or total_pages}")
                b_metric.metric("Books Scraped", f"{book_count}")

            scraper = BookScraper(delay_seconds=rate_delay)

            try:
                raw_books, summary = scraper.scrape_catalogue(
                    max_pages=pages_limit,
                    fetch_details=fetch_details,
                    progress_callback=update_progress
                )

                # Clean dataset
                status_box.info("🧹 Cleaning and validating scraped records...")
                clean_df = clean_books_dataset(raw_books)

                # Persist raw snapshot
                os.makedirs(os.path.dirname(RAW_CSV_PATH), exist_ok=True)
                pd.DataFrame(raw_books).to_csv(RAW_CSV_PATH, index=False)

                # Save to database
                saved = db.save_books(clean_df)

                # Log run in DB
                db.log_scraping_run(
                    pages_scraped=summary["pages_scraped"],
                    books_scraped=len(clean_df),
                    duration_seconds=summary["elapsed_seconds"],
                    status="SUCCESS",
                    details=f"Scope: {scope_choice}, Details: {fetch_details}"
                )

                # Export clean CSV
                db.export_to_csv(CLEAN_CSV_PATH)

                progress_bar.progress(1.0)
                status_box.success(f"🎉 Scraping run complete! Saved {saved} books in {summary['elapsed_seconds']} seconds.")
                st.balloons()

            except Exception as e:
                status_box.error(f"❌ Scraping encountered an error: {e}")
                db.log_scraping_run(
                    pages_scraped=0,
                    books_scraped=0,
                    duration_seconds=0.0,
                    status="FAILED",
                    details=str(e)
                )
            finally:
                st.session_state["is_scraping"] = False
                time.sleep(1)
                st.rerun()


# ---------------------------------------------------------
# VIEW 5: Dataset Management
# ---------------------------------------------------------
elif nav_selection == "💾 Dataset Management":
    st.markdown("## 💾 Dataset Management & Exports")
    st.markdown("Inspect raw vs. cleaned data tables, check database storage stats, and download CSV artifacts.")

    d_tab1, d_tab2, d_tab3 = st.tabs(["✨ Cleaned Dataset", "📝 Raw Data Snapshot", "🗄️ Database Audit Log"])

    with d_tab1:
        st.markdown("### Processed & Cleaned Dataset")
        if df.empty:
            st.info("No cleaned dataset available. Please run a scrape first.")
        else:
            st.markdown(f"**Shape:** `{df.shape[0]} rows` × `{df.shape[1]} columns`")

            # CSV Download Button
            csv_data = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Cleaned Dataset (CSV)",
                data=csv_data,
                file_name="books_cleaned.csv",
                mime="text/csv",
                use_container_width=True,
            )

            st.dataframe(df, use_container_width=True)

    with d_tab2:
        st.markdown("### Raw Scraped Data (Pre-Cleaning)")
        if os.path.exists(RAW_CSV_PATH):
            raw_df = pd.read_csv(RAW_CSV_PATH)
            st.markdown(f"**Shape:** `{raw_df.shape[0]} rows` × `{raw_df.shape[1]} columns`")

            raw_bytes = raw_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Raw Dataset (CSV)",
                data=raw_bytes,
                file_name="books_raw.csv",
                mime="text/csv",
                use_container_width=True,
            )

            st.dataframe(raw_df, use_container_width=True)
        else:
            st.info("No raw snapshot CSV found yet. Run a scrape to generate one.")

    with d_tab3:
        st.markdown("### Scraping Run History (Audit Table)")
        with db.get_connection() as conn:
            runs_df = pd.read_sql_query("SELECT * FROM scraping_runs ORDER BY id DESC", conn)
        if not runs_df.empty:
            st.dataframe(runs_df, use_container_width=True, hide_index=True)
        else:
            st.info("No scraping runs recorded in history.")
