"""
BookScope - Book Data Scraping & Intelligence Dashboard
A modern, light-themed analytics dashboard built for CodeAlpha Data Analytics Internship.
"""

import os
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
# Page Configuration
# ---------------------------------------------------------
st.set_page_config(
    page_title="BookScope | Intelligence Dashboard",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# Custom Modern Light-Theme CSS
# ---------------------------------------------------------
st.markdown("""
<style>
    /* Google Font Import */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Main container clean spacing */
    .main .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2.5rem;
        max-width: 96%;
    }

    /* Hero Banner */
    .hero-banner {
        background: linear-gradient(135deg, #ffffff 0%, #f0fdf4 50%, #eff6ff 100%);
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 1.5rem 1.8rem;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.05);
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        color: #0f172a;
        margin: 0;
        letter-spacing: -0.02em;
    }
    .hero-subtitle {
        font-size: 0.95rem;
        color: #64748b;
        margin-top: 0.35rem;
        margin-bottom: 0;
    }

    /* Modern Light KPI Cards */
    .kpi-wrapper {
        border-radius: 14px;
        padding: 1.25rem 1.4rem;
        border: 1px solid #e2e8f0;
        background: #ffffff;
        box-shadow: 0 2px 8px -1px rgba(0, 0, 0, 0.04);
        transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
        height: 100%;
    }
    .kpi-wrapper:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 25px -3px rgba(0, 0, 0, 0.08);
        border-color: #cbd5e1;
    }
    .kpi-badge {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        padding: 0.25rem 0.6rem;
        border-radius: 6px;
        margin-bottom: 0.6rem;
    }
    .kpi-val {
        font-size: 2rem;
        font-weight: 800;
        color: #0f172a;
        line-height: 1.15;
    }
    .kpi-footer {
        font-size: 0.78rem;
        color: #64748b;
        margin-top: 0.45rem;
        font-weight: 500;
    }

    /* Distinct Card Tints */
    .kpi-blue { border-left: 4px solid #3b82f6; }
    .kpi-blue .kpi-badge { background: #dbeafe; color: #1d4ed8; }

    .kpi-emerald { border-left: 4px solid #10b981; }
    .kpi-emerald .kpi-badge { background: #d1fae5; color: #047857; }

    .kpi-purple { border-left: 4px solid #8b5cf6; }
    .kpi-purple .kpi-badge { background: #ede9fe; color: #6d28d9; }

    .kpi-amber { border-left: 4px solid #f59e0b; }
    .kpi-amber .kpi-badge { background: #fef3c7; color: #b45309; }

    /* Category Pill Badge */
    .genre-chip {
        display: inline-block;
        background: #f1f5f9;
        color: #334155;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        border: 1px solid #e2e8f0;
    }

    /* Book Inspector Card */
    .inspector-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.5rem;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# Database & Resources
# ---------------------------------------------------------
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "books.db")
RAW_CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "raw", "books_raw.csv")
CLEAN_CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "processed", "books_cleaned.csv")

@st.cache_resource
def get_db():
    manager = DatabaseManager(DB_PATH)
    # Auto-seed database from verified processed dataset if empty (e.g. fresh cloud deploy)
    if manager.get_book_count() == 0 and os.path.exists(CLEAN_CSV_PATH):
        try:
            seed_df = pd.read_csv(CLEAN_CSV_PATH)
            if not seed_df.empty:
                manager.save_books(seed_df)
                manager.log_scraping_run(
                    pages_scraped=1,
                    books_scraped=len(seed_df),
                    duration_seconds=9.8,
                    status="SUCCESS",
                    details="Auto-seeded from initial verified dataset"
                )
        except Exception:
            pass
    return manager

db = get_db()

def fetch_data() -> pd.DataFrame:
    return db.get_all_books()


if "is_scraping" not in st.session_state:
    st.session_state["is_scraping"] = False


# ---------------------------------------------------------
# Plotly Unified Light Theme Helper
# ---------------------------------------------------------
def apply_chart_theme(fig, height=360):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=30, b=30),
        font=dict(family="Plus Jakarta Sans, sans-serif", size=12, color="#334155"),
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        xaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False),
    )
    return fig


# ---------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="padding: 0.5rem 0 1rem 0;">
        <div style="display: flex; align-items: center; gap: 10px;">
            <span style="font-size: 2rem;">📚</span>
            <div>
                <h3 style="margin: 0; font-weight: 800; color: #0f172a; font-size: 1.35rem;">BookScope</h3>
                <span style="font-size: 0.75rem; color: #64748b; font-weight: 600;">Data Intelligence Suite</span>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    nav = st.radio(
        "Navigation",
        [
            "📊 Executive Dashboard",
            "🔍 Book Explorer",
            "📈 Visual Analytics",
            "⚡ Web Scraper Control",
            "💾 Dataset & Exports",
        ],
        index=0,
        label_visibility="collapsed"
    )

    st.markdown("---")

    # Live Database Status Card
    total_books_db = db.get_book_count()
    cats_db = db.get_categories_count()
    last_run = db.get_last_run()

    with st.container(border=True):
        st.markdown("**🗄️ Database Live Status**")
        st.caption("SQLite Repository • `data/books.db`")
        col_db1, col_db2 = st.columns(2)
        col_db1.metric("Books", f"{total_books_db:,}")
        col_db2.metric("Genres", f"{cats_db}")

        if last_run:
            st.caption(f"🕒 Last Scrape: `{last_run.get('created_at', 'N/A')}`")
        else:
            st.caption("No scrape logged yet.")

    st.markdown("---")
    st.markdown("""
    <div style="font-size: 0.75rem; color: #94a3b8; text-align: center;">
        <b>CodeAlpha Internship</b> • Task 1<br>
        Web Scraping & Analytics
    </div>
    """, unsafe_allow_html=True)

    st.link_button(
        "⭐ View on GitHub",
        "https://github.com/dishasatam/CodeAlpha_BookScope",
        width="stretch",
    )


# ---------------------------------------------------------
# Load Data & Analytics Engine
# ---------------------------------------------------------
df = fetch_data()
analyzer = BookAnalyzer(df)


# ---------------------------------------------------------
# VIEW 1: Executive Dashboard
# ---------------------------------------------------------
if nav == "📊 Executive Dashboard":
    # Hero Banner
    st.markdown("""
    <div class="hero-banner">
        <h1 class="hero-title">Book Intelligence & Market Dashboard</h1>
        <p class="hero-subtitle">
            Comprehensive competitive catalogue intelligence collected from <b>Books to Scrape</b>.
        </p>
    </div>
    """, unsafe_allow_html=True)

    if df.empty:
        st.info("No records in the database. Head over to **⚡ Web Scraper Control** to start scraping!")
    else:
        kpis = analyzer.get_summary_kpis()

        # Row 1: KPI Cards with Light Pastel Tints
        k1, k2, k3, k4 = st.columns(4)

        with k1:
            st.markdown(f"""
            <div class="kpi-wrapper kpi-blue">
                <span class="kpi-badge">Total Catalog</span>
                <div class="kpi-val">{kpis['total_books']:,}</div>
                <div class="kpi-footer">📚 Verified unique books</div>
            </div>
            """, unsafe_allow_html=True)

        with k2:
            st.markdown(f"""
            <div class="kpi-wrapper kpi-emerald">
                <span class="kpi-badge">Categories</span>
                <div class="kpi-val">{kpis['total_categories']}</div>
                <div class="kpi-footer">🏷️ Distinct book genres</div>
            </div>
            """, unsafe_allow_html=True)

        with k3:
            st.markdown(f"""
            <div class="kpi-wrapper kpi-purple">
                <span class="kpi-badge">Average Price</span>
                <div class="kpi-val">£{kpis['avg_price']:.2f}</div>
                <div class="kpi-footer">Min: £{kpis['min_price']:.2f} | Max: £{kpis['max_price']:.2f}</div>
            </div>
            """, unsafe_allow_html=True)

        with k4:
            st.markdown(f"""
            <div class="kpi-wrapper kpi-amber">
                <span class="kpi-badge">Average Rating</span>
                <div class="kpi-val">⭐ {kpis['avg_rating']:.2f}</div>
                <div class="kpi-footer">📦 {kpis['in_stock_count']} in stock ({kpis['total_stock_units']} units)</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Row 2: Charts (Category Distribution + Ratings Donut)
        col_c1, col_c2 = st.columns([1.3, 1])

        with col_c1:
            with st.container(border=True):
                st.markdown("#### 🏆 Top Categories by Book Volume")
                st.caption("Distribution of book count colored by average category price (£)")
                cat_metrics = analyzer.get_category_metrics().head(6)
                if not cat_metrics.empty:
                    fig_cat = px.bar(
                        cat_metrics,
                        x="book_count",
                        y="category",
                        orientation="h",
                        text="book_count",
                        labels={"book_count": "Book Count", "category": "Genre"},
                        color="avg_price",
                        color_continuous_scale="Tealgrn",
                    )
                    fig_cat.update_layout(yaxis=dict(autorange="reversed"))
                    apply_chart_theme(fig_cat, height=300)
                    st.plotly_chart(fig_cat)

        with col_c2:
            with st.container(border=True):
                st.markdown("#### ⭐ Customer Rating Breakdown")
                st.caption("Proportion of ratings from 1 to 5 stars")
                rating_df = analyzer.get_rating_distribution()
                fig_pie = px.pie(
                    rating_df,
                    names=[f"{r} Star{'s' if r > 1 else ''}" for r in rating_df["star_rating"]],
                    values="count",
                    hole=0.52,
                    color_discrete_sequence=["#e2e8f0", "#93c5fd", "#60a5fa", "#3b82f6", "#1e40af"],
                )
                apply_chart_theme(fig_pie, height=300)
                st.plotly_chart(fig_pie)

        # Row 3: Quick Extremes
        st.markdown("### 💎 Market Price Extremes")
        col_ex1, col_ex2 = st.columns(2)

        with col_ex1:
            with st.container(border=True):
                st.markdown("##### 🔺 Top 3 Most Premium Books")
                st.dataframe(
                    analyzer.get_top_expensive_books(3)[["title", "category", "price", "star_rating"]],
                    hide_index=True,
                )

        with col_ex2:
            with st.container(border=True):
                st.markdown("##### 🔻 Top 3 Most Budget-Friendly Books")
                st.dataframe(
                    analyzer.get_top_affordable_books(3)[["title", "category", "price", "star_rating"]],
                    hide_index=True,
                )


# ---------------------------------------------------------
# VIEW 2: Book Explorer
# ---------------------------------------------------------
elif nav == "🔍 Book Explorer":
    st.markdown("## 🔍 Interactive Book Explorer")
    st.markdown("Filter, drill down, and inspect individual book details across multiple dimensions.")

    if df.empty:
        st.info("No books available. Please scrape catalogue pages first.")
    else:
        # Multi-filter Panel in clean container
        with st.container(border=True):
            st.markdown("##### 🛠️ Query & Filter Controls")
            f1, f2, f3 = st.columns([1.6, 1.2, 1])

            with f1:
                search_q = st.text_input("Search Book Title", placeholder="Type title keywords (e.g. Attic, Sapiens, Music)...")

            with f2:
                all_cats = sorted(df["category"].dropna().unique().tolist())
                selected_cats = st.multiselect("Category / Genre", all_cats, default=[])

            with f3:
                selected_ratings = st.multiselect("Star Rating", [1, 2, 3, 4, 5], default=[])

            f4, f5 = st.columns([2, 1])
            with f4:
                min_p = float(df["price"].min()) if not df.empty else 0.0
                max_p = float(df["price"].max()) if not df.empty else 100.0
                price_range = st.slider("Price Filter (£)", min_value=min_p, max_value=max_p, value=(min_p, max_p))

            with f5:
                st.markdown("<div style='height: 25px;'></div>", unsafe_allow_html=True)
                in_stock_only = st.checkbox("Only Show In-Stock Books", value=False)

        # Run multi-criteria filter
        filtered_df = analyzer.filter_books(
            search_query=search_q,
            categories=selected_cats if selected_cats else None,
            min_price=price_range[0],
            max_price=price_range[1],
            ratings=selected_ratings if selected_ratings else None,
            in_stock_only=in_stock_only,
        )

        st.markdown(f"**Found `{len(filtered_df)}` matching books:**")

        # Table Display
        display_cols = [c for c in ["title", "category", "price", "star_rating", "availability", "stock_quantity", "upc", "product_url"] if c in filtered_df.columns]
        st.dataframe(
            filtered_df[display_cols],
            hide_index=True,
            column_config={
                "price": st.column_config.NumberColumn("Price (£)", format="£%.2f"),
                "star_rating": st.column_config.NumberColumn("Rating", format="%d ⭐"),
                "product_url": st.column_config.LinkColumn("Product Link", display_text="Open on Site"),
            }
        )

        # Single Book Deep Inspector
        if not filtered_df.empty:
            st.markdown("### 📖 Detailed Book Inspection")
            selected_title = st.selectbox(
                "Select a book to inspect full synopsis & cover art:",
                filtered_df["title"].tolist()
            )
            book_row = filtered_df[filtered_df["title"] == selected_title].iloc[0]

            with st.container(border=True):
                i_col1, i_col2 = st.columns([1, 2.5])

                with i_col1:
                    img_url = book_row.get("image_url")
                    if img_url and isinstance(img_url, str) and img_url.startswith("http"):
                        st.image(img_url, caption=book_row["title"])
                    else:
                        st.info("No cover image available")

                with i_col2:
                    st.subheader(book_row["title"])
                    st.markdown(f"""
                    <span class="genre-chip">{book_row.get('category', 'General')}</span> &nbsp;
                    <b>Price:</b> `£{book_row.get('price', 0.0):.2f}` &nbsp;|&nbsp;
                    <b>Rating:</b> `{'⭐' * int(book_row.get('star_rating', 0) or 0)}` &nbsp;|&nbsp;
                    <b>Stock:</b> `{book_row.get('availability', 'In Stock')}` ({book_row.get('stock_quantity', 'N/A')} available)
                    """, unsafe_allow_html=True)
                    st.markdown(f"**UPC:** `{book_row.get('upc', 'N/A')}`")
                    st.markdown("**Product Description:**")
                    st.write(book_row.get("description") or "No description provided.")


# ---------------------------------------------------------
# VIEW 3: Visual Analytics
# ---------------------------------------------------------
elif nav == "📈 Visual Analytics":
    st.markdown("## 📈 Deep-Dive Visual Analytics")
    st.markdown("Interactive distributions, price comparisons, and rating statistics powered by Plotly.")

    if df.empty:
        st.info("No books available for analytics.")
    else:
        v_tab1, v_tab2, v_tab3 = st.tabs(["📊 Category Dynamics", "⭐ Ratings & Availability", "💎 Price Extremes"])

        with v_tab1:
            col_v1, col_v2 = st.columns(2)

            with col_v1:
                with st.container(border=True):
                    st.markdown("##### Category Book Volume")
                    cat_metrics = analyzer.get_category_metrics()
                    fig_cnt = px.bar(
                        cat_metrics,
                        x="category",
                        y="book_count",
                        labels={"category": "Genre", "book_count": "Books"},
                        color="book_count",
                        color_continuous_scale="Blues",
                    )
                    apply_chart_theme(fig_cnt, height=360)
                    fig_cnt.update_layout(xaxis_tickangle=-40)
                    st.plotly_chart(fig_cnt)

            with col_v2:
                with st.container(border=True):
                    st.markdown("##### Average Price by Category (£)")
                    fig_prc = px.bar(
                        cat_metrics.sort_values(by="avg_price", ascending=False),
                        x="category",
                        y="avg_price",
                        labels={"category": "Genre", "avg_price": "Avg Price (£)"},
                        color="avg_price",
                        color_continuous_scale="Purples",
                    )
                    apply_chart_theme(fig_prc, height=360)
                    fig_prc.update_layout(xaxis_tickangle=-40)
                    st.plotly_chart(fig_prc)

            with st.container(border=True):
                st.markdown("##### Catalogue-Wide Price Distribution Histogram")
                fig_hist = px.histogram(
                    df,
                    x="price",
                    nbins=25,
                    marginal="box",
                    labels={"price": "Book Price (£)"},
                    color_discrete_sequence=["#2563eb"],
                )
                apply_chart_theme(fig_hist, height=340)
                st.plotly_chart(fig_hist)

        with v_tab2:
            col_r1, col_r2 = st.columns(2)

            with col_r1:
                with st.container(border=True):
                    st.markdown("##### Star Rating Frequency")
                    rating_dist = analyzer.get_rating_distribution()
                    fig_stars = px.bar(
                        rating_dist,
                        x="star_rating",
                        y="count",
                        text="count",
                        labels={"star_rating": "Stars", "count": "Number of Books"},
                        color="star_rating",
                        color_continuous_scale="YlOrBr",
                    )
                    apply_chart_theme(fig_stars, height=350)
                    st.plotly_chart(fig_stars)

            with col_r2:
                with st.container(border=True):
                    st.markdown("##### Inventory Availability Split")
                    avail_dist = analyzer.get_availability_distribution()
                    fig_av = px.pie(
                        avail_dist,
                        names="availability",
                        values="count",
                        hole=0.45,
                        color_discrete_sequence=["#10b981", "#ef4444"],
                    )
                    apply_chart_theme(fig_av, height=350)
                    st.plotly_chart(fig_av)

        with v_tab3:
            col_t1, col_t2 = st.columns(2)

            with col_t1:
                with st.container(border=True):
                    st.markdown("##### 🔺 Top 10 Most Expensive Books")
                    top_exp = analyzer.get_top_expensive_books(10)
                    fig_exp = px.bar(
                        top_exp,
                        x="price",
                        y="title",
                        orientation="h",
                        labels={"price": "Price (£)", "title": "Book Title"},
                        color="price",
                        color_continuous_scale="Reds",
                    )
                    apply_chart_theme(fig_exp, height=440)
                    fig_exp.update_layout(yaxis=dict(autorange="reversed"))
                    st.plotly_chart(fig_exp)

            with col_t2:
                with st.container(border=True):
                    st.markdown("##### 🔻 Top 10 Most Affordable Books")
                    top_aff = analyzer.get_top_affordable_books(10)
                    fig_aff = px.bar(
                        top_aff,
                        x="price",
                        y="title",
                        orientation="h",
                        labels={"price": "Price (£)", "title": "Book Title"},
                        color="price",
                        color_continuous_scale="Greens",
                    )
                    apply_chart_theme(fig_aff, height=440)
                    fig_aff.update_layout(yaxis=dict(autorange="reversed"))
                    st.plotly_chart(fig_aff)


# ---------------------------------------------------------
# VIEW 4: Web Scraper Control
# ---------------------------------------------------------
elif nav == "⚡ Web Scraper Control":
    st.markdown("## ⚡ Live Web Scraper Control Center")
    st.markdown("Trigger automated scraping jobs directly on [Books to Scrape](https://books.toscrape.com/) with real-time feedback.")

    if st.session_state["is_scraping"]:
        st.warning("⏳ A scraping job is currently running. Please wait for it to finish.")
    else:
        with st.container(border=True):
            st.markdown("### ⚙️ Scraper Configuration")

            with st.form("scraper_run_form"):
                scope = st.radio(
                    "Catalogue Scraping Scope:",
                    [
                        "Quick Test (1 page • 20 books)",
                        "Sample Batch (3 pages • 60 books)",
                        "Medium Batch (5 pages • 100 books)",
                        "Complete Catalogue (All discovered pages)",
                    ],
                    index=0,
                )

                fetch_details = st.checkbox(
                    "Fetch Book Detail Pages (Retrieves Category, Description, Exact Stock, UPC)",
                    value=True,
                    help="Visits each book product page for deep analytics fields."
                )

                delay = st.slider(
                    "Polite Request Delay (seconds)",
                    min_value=0.1,
                    max_value=1.5,
                    value=0.2,
                    step=0.1,
                    help="Prevents server congestion."
                )

                submit_scrape = st.form_submit_button("🚀 Start Web Scraper", width="stretch")

            if submit_scrape:
                if "1 page" in scope:
                    pages_limit = 1
                elif "3 pages" in scope:
                    pages_limit = 3
                elif "5 pages" in scope:
                    pages_limit = 5
                else:
                    pages_limit = None

                st.session_state["is_scraping"] = True

                progress_bar = st.progress(0.0)
                status_box = st.empty()
                m_cols = st.columns(3)
                p_met = m_cols[0].empty()
                b_met = m_cols[1].empty()
                t_met = m_cols[2].empty()

                def update_cb(curr_p: int, tot_p: int, count: int, msg: str):
                    pct = min(1.0, curr_p / max(1, tot_p if pages_limit is None else pages_limit))
                    progress_bar.progress(pct)
                    status_box.info(f"🔄 {msg}")
                    p_met.metric("Pages", f"{curr_p} / {pages_limit or tot_p}")
                    b_met.metric("Books Scraped", f"{count}")

                scraper = BookScraper(delay_seconds=delay)

                try:
                    raw_books, summary = scraper.scrape_catalogue(
                        max_pages=pages_limit,
                        fetch_details=fetch_details,
                        progress_callback=update_cb,
                    )

                    status_box.info("🧹 Cleaning and validating scraped records...")
                    clean_df = clean_books_dataset(raw_books)

                    # Save raw
                    os.makedirs(os.path.dirname(RAW_CSV_PATH), exist_ok=True)
                    pd.DataFrame(raw_books).to_csv(RAW_CSV_PATH, index=False)

                    # Save to DB
                    saved = db.save_books(clean_df)

                    # Log audit run
                    db.log_scraping_run(
                        pages_scraped=summary["pages_scraped"],
                        books_scraped=len(clean_df),
                        duration_seconds=summary["elapsed_seconds"],
                        status="SUCCESS",
                        details=f"Scope: {scope}, Details: {fetch_details}",
                    )

                    # Export clean CSV
                    db.export_to_csv(CLEAN_CSV_PATH)

                    progress_bar.progress(1.0)
                    status_box.success(f"🎉 Scraping complete! Saved {saved} books in {summary['elapsed_seconds']}s.")
                    st.balloons()

                except Exception as e:
                    status_box.error(f"❌ Scraping error: {e}")
                    db.log_scraping_run(0, 0, 0.0, "FAILED", str(e))
                finally:
                    st.session_state["is_scraping"] = False
                    time.sleep(1)
                    st.rerun()


# ---------------------------------------------------------
# VIEW 5: Dataset & Exports
# ---------------------------------------------------------
elif nav == "💾 Dataset & Exports":
    st.markdown("## 💾 Dataset Management & Exports")
    st.markdown("Preview raw and cleaned datasets, inspect SQLite audit logs, and download CSV artifacts.")

    t1, t2, t3 = st.tabs(["✨ Cleaned Dataset", "📝 Raw Data Snapshot", "🗄️ Database Audit Log"])

    with t1:
        if df.empty:
            st.info("No cleaned dataset available.")
        else:
            st.markdown(f"**Cleaned Records:** `{df.shape[0]} rows` × `{df.shape[1]} columns`")

            csv_bytes = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Cleaned Dataset (CSV)",
                data=csv_bytes,
                file_name="books_cleaned.csv",
                mime="text/csv",
                width="stretch",
            )
            st.dataframe(df)

    with t2:
        if os.path.exists(RAW_CSV_PATH):
            raw_df = pd.read_csv(RAW_CSV_PATH)
            st.markdown(f"**Raw Snapshot:** `{raw_df.shape[0]} rows` × `{raw_df.shape[1]} columns`")

            raw_bytes = raw_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Raw Dataset (CSV)",
                data=raw_bytes,
                file_name="books_raw.csv",
                mime="text/csv",
                width="stretch",
            )
            st.dataframe(raw_df)
        else:
            st.info("No raw snapshot file found. Run a scrape to generate one.")

    with t3:
        st.markdown("##### Scraping Session Audit Log (`scraping_runs` table)")
        with db.get_connection() as conn:
            runs_df = pd.read_sql_query("SELECT * FROM scraping_runs ORDER BY id DESC", conn)
        if not runs_df.empty:
            st.dataframe(runs_df, hide_index=True)
        else:
            st.info("No runs recorded yet.")
