"""
BookScope - Book Data Scraping & Intelligence Dashboard
A modern, light-themed analytics dashboard built for CodeAlpha Data Analytics Internship.
"""

import os
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.express as px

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
# Custom Modern Light-Theme Styling
# ---------------------------------------------------------
st.markdown("""
<style>
    .main .block-container {
        padding-top: 1.25rem;
        padding-bottom: 2.5rem;
        max-width: 96%;
    }

    /* Hero Banner */
    .hero-banner {
        background: linear-gradient(135deg, #ffffff 0%, #f0fdf4 50%, #eff6ff 100%);
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 1.4rem 1.8rem;
        margin-bottom: 1.4rem;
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
        color: #475569;
        margin-top: 0.35rem;
        margin-bottom: 0;
    }

    /* Modern Light KPI Cards */
    .kpi-wrapper {
        border-radius: 14px;
        padding: 1.15rem 1.3rem;
        border: 1px solid #e2e8f0;
        background: #ffffff;
        box-shadow: 0 2px 8px -1px rgba(0, 0, 0, 0.04);
        transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
        min-height: 146px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
    }
    .kpi-wrapper:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 25px -3px rgba(0, 0, 0, 0.08);
        border-color: #cbd5e1;
    }
    .kpi-badge {
        display: inline-block;
        align-self: flex-start;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        padding: 0.24rem 0.6rem;
        border-radius: 6px;
        margin-bottom: 0.45rem;
    }
    .kpi-val {
        font-size: 1.7rem;
        font-weight: 800;
        color: #0f172a;
        line-height: 1.15;
        white-space: nowrap;
    }
    .kpi-footer {
        font-size: 0.78rem;
        color: #64748b;
        margin-top: 0.45rem;
        font-weight: 500;
    }

    .kpi-blue { border-left: 4px solid #3b82f6; }
    .kpi-blue .kpi-badge { background: #dbeafe; color: #1d4ed8; }

    .kpi-emerald { border-left: 4px solid #10b981; }
    .kpi-emerald .kpi-badge { background: #d1fae5; color: #047857; }

    .kpi-purple { border-left: 4px solid #8b5cf6; }
    .kpi-purple .kpi-badge { background: #ede9fe; color: #6d28d9; }

    .kpi-amber { border-left: 4px solid #f59e0b; }
    .kpi-amber .kpi-badge { background: #fef3c7; color: #b45309; }

    .genre-chip {
        display: inline-block;
        background: #f1f5f9;
        color: #334155;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.2rem 0.65rem;
        border-radius: 20px;
        border: 1px solid #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# Database & Cached Data Loaders
# ---------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "books.db")
RAW_CSV_PATH = os.path.join(BASE_DIR, "data", "raw", "books_raw.csv")
CLEAN_CSV_PATH = os.path.join(BASE_DIR, "data", "processed", "books_cleaned.csv")


@st.cache_resource
def get_db() -> DatabaseManager:
    manager = DatabaseManager(DB_PATH)
    # Auto-seed SQLite from the verified processed dataset if empty (e.g., fresh cloud deploy)
    if manager.get_book_count() == 0 and os.path.exists(CLEAN_CSV_PATH):
        try:
            seed_df = pd.read_csv(CLEAN_CSV_PATH)
            if not seed_df.empty:
                manager.save_books(seed_df)
                manager.log_scraping_run(
                    pages_scraped=max(1, len(seed_df) // 20),
                    books_scraped=len(seed_df),
                    duration_seconds=0.0,
                    status="SUCCESS",
                    details="Auto-seeded from verified processed dataset"
                )
        except Exception:
            pass
    return manager


db = get_db()


@st.cache_data(ttl=300)
def load_books_data() -> pd.DataFrame:
    return db.get_all_books()


@st.cache_data(ttl=300)
def load_runs_data() -> pd.DataFrame:
    return db.get_scraping_runs(limit=50)


def refresh_cached_data() -> None:
    load_books_data.clear()
    load_runs_data.clear()


# Initialize session state flags
if "is_scraping" not in st.session_state:
    st.session_state["is_scraping"] = False
if "last_scrape_summary" not in st.session_state:
    st.session_state["last_scrape_summary"] = None


# ---------------------------------------------------------
# Plotly Unified Light Theme Helper
# ---------------------------------------------------------
def apply_chart_theme(fig, height: int = 360):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=28, b=28),
        font=dict(family="Plus Jakarta Sans, sans-serif", size=12, color="#334155"),
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        xaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False),
    )
    return fig


def format_timestamp(ts_str: str | None) -> str:
    if not ts_str or pd.isna(ts_str):
        return "Not recorded yet"
    try:
        dt = datetime.fromisoformat(str(ts_str).replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    except Exception:
        return str(ts_str)[:19]


# ---------------------------------------------------------
# Load Data & Analytics Engine
# ---------------------------------------------------------
df = load_books_data()
runs_df = load_runs_data()
analyzer = BookAnalyzer(df)

last_scraped_ts = None
if not df.empty and "scraped_at" in df.columns:
    valid_ts = df["scraped_at"].dropna()
    if not valid_ts.empty:
        last_scraped_ts = format_timestamp(str(valid_ts.max()))
if not last_scraped_ts and not runs_df.empty:
    last_scraped_ts = format_timestamp(str(runs_df.iloc[0].get("created_at")))
if not last_scraped_ts:
    last_scraped_ts = "No scrape logged yet"


# ---------------------------------------------------------
# Sidebar Navigation & Live Status
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("""
    <div style="padding: 0.4rem 0 0.8rem 0;">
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
        key="nav_menu",
        label_visibility="collapsed",
    )

    st.markdown("---")

    with st.container(border=True):
        st.markdown("**🗄️ Database Live Status**")
        st.caption("SQLite Repository • `data/books.db`")
        col_db1, col_db2 = st.columns(2)
        col_db1.metric("Books", f"{len(df):,}")
        col_db2.metric("Genres", f"{df['category'].nunique() if not df.empty else 0}")
        st.caption(f"🕒 Last Scrape: {last_scraped_ts}")

    st.markdown("---")
    st.markdown("""
    <div style="font-size: 0.75rem; color: #64748b; text-align: center; margin-bottom: 0.6rem;">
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
# VIEW 1: Executive Dashboard
# ---------------------------------------------------------
if nav == "📊 Executive Dashboard":
    st.markdown(f"""
    <div class="hero-banner">
        <h1 class="hero-title">Book Intelligence & Market Dashboard</h1>
        <p class="hero-subtitle">
            Competitive catalogue analytics collected from <b>Books to Scrape</b> &nbsp;•&nbsp;
            Last dataset snapshot: <b>{last_scraped_ts}</b>
        </p>
    </div>
    """, unsafe_allow_html=True)

    if df.empty:
        st.info(
            "No records in the database yet. Open **⚡ Web Scraper Control** in the sidebar to collect data.",
            icon="ℹ️",
        )
    else:
        kpis = analyzer.get_summary_kpis()

        # Row 1: KPI Cards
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
                <span class="kpi-badge">Mean / Median Price</span>
                <div class="kpi-val">£{kpis['avg_price']:.2f} <span style="font-size:1rem;color:#64748b;font-weight:600;">/ £{kpis['median_price']:.2f}</span></div>
                <div class="kpi-footer">Range: £{kpis['min_price']:.2f} – £{kpis['max_price']:.2f}</div>
            </div>
            """, unsafe_allow_html=True)

        with k4:
            st.markdown(f"""
            <div class="kpi-wrapper kpi-amber">
                <span class="kpi-badge">Rating & Stock</span>
                <div class="kpi-val">⭐ {kpis['avg_rating']:.2f} / 5</div>
                <div class="kpi-footer">📦 {kpis['in_stock_count']:,} available ({kpis['total_stock_units']:,} units)</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Executive Key Analytical Findings
        insights = analyzer.get_executive_insights()
        if insights:
            with st.container(border=True):
                st.markdown("#### 🧠 Key Analytical Findings (Computed from Live Dataset)")
                ins_cols = st.columns(2)
                for idx, item in enumerate(insights):
                    ins_cols[idx % 2].markdown(f"- {item}")

        st.markdown("<br>", unsafe_allow_html=True)

        # Row 2: Category Distribution + Ratings Donut
        col_c1, col_c2 = st.columns([1.3, 1])

        with col_c1:
            with st.container(border=True):
                st.markdown("#### 🏆 Top Categories by Book Volume")
                st.caption("Top 10 genres ranked by book count and colored by average price (£)")
                cat_metrics = analyzer.get_category_metrics().head(10)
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
                    apply_chart_theme(fig_cat, height=320)
                    st.plotly_chart(
                        fig_cat,
                        alt="Horizontal bar chart of top book categories by volume",
                    )

        with col_c2:
            with st.container(border=True):
                st.markdown("#### ⭐ Customer Rating Breakdown")
                st.caption("Share of books across 1 to 5 star ratings")
                rating_df = analyzer.get_rating_distribution()
                fig_pie = px.pie(
                    rating_df,
                    names=[f"{r} Star{'s' if r > 1 else ''}" for r in rating_df["star_rating"]],
                    values="count",
                    hole=0.52,
                    color_discrete_sequence=["#cbd5e1", "#93c5fd", "#60a5fa", "#3b82f6", "#1d4ed8"],
                )
                apply_chart_theme(fig_pie, height=320)
                st.plotly_chart(
                    fig_pie,
                    alt="Donut chart of customer star rating proportions",
                )

        # Row 3: Market Price Extremes
        st.markdown("### 💎 Market Price Extremes")
        col_ex1, col_ex2 = st.columns(2)

        price_table_cfg = {
            "title": "Book Title",
            "category": "Category",
            "price": st.column_config.NumberColumn("Price (£)", format="£%.2f"),
            "star_rating": st.column_config.NumberColumn("Rating", format="%d ⭐"),
        }

        with col_ex1:
            with st.container(border=True):
                st.markdown("##### 🔺 Top 5 Most Expensive Books")
                st.dataframe(
                    analyzer.get_top_expensive_books(5)[["title", "category", "price", "star_rating"]],
                    hide_index=True,
                    column_config=price_table_cfg,
                    alt="Top 5 most expensive books",
                )

        with col_ex2:
            with st.container(border=True):
                st.markdown("##### 🔻 Top 5 Most Budget-Friendly Books")
                st.dataframe(
                    analyzer.get_top_affordable_books(5)[["title", "category", "price", "star_rating"]],
                    hide_index=True,
                    column_config=price_table_cfg,
                    alt="Top 5 most affordable books",
                )


# ---------------------------------------------------------
# VIEW 2: Book Explorer
# ---------------------------------------------------------
elif nav == "🔍 Book Explorer":
    st.markdown("## 🔍 Interactive Book Explorer")
    st.markdown("Search, filter, and inspect individual book listings across multiple dimensions.")

    if df.empty:
        st.info("No books available. Please scrape catalogue pages first.")
    else:
        with st.container(border=True):
            st.markdown("##### 🛠️ Query & Filter Controls")
            f1, f2, f3 = st.columns([1.6, 1.2, 1])

            with f1:
                search_q = st.text_input(
                    "Search Book Title",
                    placeholder="Type title keywords (e.g. Attic, Sapiens, Music)...",
                    key="explorer_search",
                )

            with f2:
                all_cats = sorted(df["category"].dropna().unique().tolist())
                selected_cats = st.multiselect(
                    "Category / Genre",
                    all_cats,
                    default=[],
                    key="explorer_categories",
                )

            with f3:
                selected_ratings = st.multiselect(
                    "Star Rating",
                    [1, 2, 3, 4, 5],
                    default=[],
                    key="explorer_ratings",
                )

            f4, f5 = st.columns([2, 1], vertical_alignment="bottom")
            with f4:
                valid_prices = df["price"].dropna()
                min_p = float(valid_prices.min()) if not valid_prices.empty else 0.0
                max_p = float(valid_prices.max()) if not valid_prices.empty else 100.0
                if min_p < max_p:
                    price_range = st.slider(
                        "Price Range (£)",
                        min_value=min_p,
                        max_value=max_p,
                        value=(min_p, max_p),
                        key="explorer_price_slider",
                    )
                else:
                    st.caption(f"Fixed Price in Dataset: £{min_p:.2f}")
                    price_range = (min_p, max_p)

            with f5:
                availability_choice = st.segmented_control(
                    "Availability Status",
                    options=["All", "In Stock", "Out of Stock"],
                    default="All",
                    key="explorer_availability",
                ) or "All"

        filtered_df = analyzer.filter_books(
            search_query=search_q,
            categories=selected_cats if selected_cats else None,
            min_price=price_range[0],
            max_price=price_range[1],
            ratings=selected_ratings if selected_ratings else None,
            availability_filter=availability_choice,
        )

        st.markdown(f"**Showing `{len(filtered_df)}` of `{len(df)}` books:**")

        if filtered_df.empty:
            st.warning(
                "No books matched your active filter criteria. Try widening the price range or clearing category/rating filters.",
                icon="🔍",
            )
        else:
            display_cols = [
                c for c in [
                    "title", "category", "price", "star_rating",
                    "availability", "stock_quantity", "upc", "product_url"
                ]
                if c in filtered_df.columns
            ]
            st.dataframe(
                filtered_df[display_cols],
                hide_index=True,
                column_config={
                    "title": "Book Title",
                    "category": "Category",
                    "price": st.column_config.NumberColumn("Price (£)", format="£%.2f"),
                    "star_rating": st.column_config.NumberColumn("Rating", format="%d ⭐"),
                    "availability": "Availability",
                    "stock_quantity": st.column_config.NumberColumn("Stock Units", format="%d"),
                    "upc": "UPC",
                    "product_url": st.column_config.LinkColumn("Product Link", display_text="Open on Site"),
                },
                alt="Filtered books catalogue table",
            )

            # Single Book Deep Inspector (indexed safely to avoid duplicate title collisions)
            st.markdown("### 📖 Detailed Book Inspection")
            selected_idx = st.selectbox(
                "Select a book to inspect full synopsis, metadata, and cover art:",
                options=filtered_df.index.tolist(),
                format_func=lambda idx: f"{filtered_df.loc[idx, 'title']} — {filtered_df.loc[idx, 'category']} (£{filtered_df.loc[idx, 'price']:.2f})",
                key="explorer_inspector_select",
            )
            book_row = filtered_df.loc[selected_idx]

            with st.container(border=True):
                i_col1, i_col2 = st.columns([1, 2.5])

                with i_col1:
                    img_url = book_row.get("image_url")
                    if isinstance(img_url, str) and img_url.startswith("http"):
                        st.image(img_url, caption=str(book_row["title"]), width="stretch")
                    else:
                        st.info("No cover image available.")

                with i_col2:
                    st.subheader(str(book_row["title"]))
                    cat_val = str(book_row.get("category") or "General")
                    price_val = float(book_row["price"]) if pd.notna(book_row.get("price")) else 0.0
                    rating_num = int(book_row["star_rating"]) if pd.notna(book_row.get("star_rating")) else 0
                    rating_stars = "⭐" * rating_num if rating_num > 0 else "Unrated"
                    avail_val = str(book_row.get("availability") or "Unknown")
                    stock_val = (
                        f"{int(book_row['stock_quantity'])} available"
                        if pd.notna(book_row.get("stock_quantity"))
                        else "Quantity not listed"
                    )
                    upc_val = str(book_row["upc"]) if pd.notna(book_row.get("upc")) else "N/A"

                    st.markdown(
                        f'<span class="genre-chip">{cat_val}</span>',
                        unsafe_allow_html=True,
                    )
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Price", f"£{price_val:.2f}")
                    m2.metric("Rating", rating_stars)
                    m3.metric("Status", avail_val)
                    m4.metric("Inventory", stock_val)

                    st.caption(f"**UPC:** `{upc_val}`")
                    st.markdown("**Product Description**")
                    desc_val = book_row.get("description")
                    st.write(str(desc_val) if pd.notna(desc_val) and str(desc_val).strip() else "No description available for this title.")


# ---------------------------------------------------------
# VIEW 3: Visual Analytics
# ---------------------------------------------------------
elif nav == "📈 Visual Analytics":
    st.markdown("## 📈 Deep-Dive Visual Analytics")
    st.markdown("Interactive distributions, category price comparisons, and rating diagnostics powered by Plotly.")

    if df.empty:
        st.info("No books available for analytics. Scrape data first from **⚡ Web Scraper Control**.")
    else:
        v_tab1, v_tab2, v_tab3, v_tab4 = st.tabs([
            "📊 Category & Price Analytics",
            "⭐ Ratings & Price Tiers",
            "💎 Extremes & Low-Rated Books",
            "📐 Statistical Summary",
        ])

        with v_tab1:
            cat_metrics = analyzer.get_category_metrics()
            col_v1, col_v2 = st.columns(2)

            with col_v1:
                with st.container(border=True):
                    st.markdown("##### Category-Wise Book Count")
                    fig_cnt = px.bar(
                        cat_metrics.head(20),
                        x="category",
                        y="book_count",
                        labels={"category": "Genre", "book_count": "Books"},
                        color="book_count",
                        color_continuous_scale="Blues",
                    )
                    apply_chart_theme(fig_cnt, height=360)
                    fig_cnt.update_layout(xaxis_tickangle=-40)
                    st.plotly_chart(fig_cnt, alt="Bar chart of book counts across categories")

            with col_v2:
                with st.container(border=True):
                    st.markdown("##### Category-Wise Average Price (£)")
                    fig_prc = px.bar(
                        cat_metrics.sort_values(by="avg_price", ascending=False).head(20),
                        x="category",
                        y="avg_price",
                        labels={"category": "Genre", "avg_price": "Avg Price (£)"},
                        color="avg_price",
                        color_continuous_scale="Purples",
                    )
                    apply_chart_theme(fig_prc, height=360)
                    fig_prc.update_layout(xaxis_tickangle=-40)
                    st.plotly_chart(fig_prc, alt="Bar chart of average prices by category")

            col_v3, col_v4 = st.columns(2)

            with col_v3:
                with st.container(border=True):
                    st.markdown("##### Price Distribution Across Top Categories")
                    cat_box_df = analyzer.get_price_distribution_by_category(top_n=12)
                    if not cat_box_df.empty:
                        fig_box = px.box(
                            cat_box_df,
                            x="category",
                            y="price",
                            color="category",
                            labels={"category": "Genre", "price": "Price (£)"},
                        )
                        apply_chart_theme(fig_box, height=360)
                        fig_box.update_layout(showlegend=False, xaxis_tickangle=-35)
                        st.plotly_chart(fig_box, alt="Box plot of price spread across top 12 categories")

            with col_v4:
                with st.container(border=True):
                    st.markdown("##### Overall Price Distribution Histogram")
                    fig_hist = px.histogram(
                        df,
                        x="price",
                        nbins=25,
                        marginal="box",
                        labels={"price": "Book Price (£)"},
                        color_discrete_sequence=["#2563eb"],
                    )
                    apply_chart_theme(fig_hist, height=360)
                    st.plotly_chart(fig_hist, alt="Histogram of overall book prices")

        with v_tab2:
            col_r1, col_r2 = st.columns(2)

            with col_r1:
                with st.container(border=True):
                    st.markdown("##### Star Rating Distribution")
                    rating_dist = analyzer.get_rating_distribution()
                    fig_stars = px.bar(
                        rating_dist,
                        x="star_rating",
                        y="count",
                        text="count",
                        labels={"star_rating": "Stars (1–5)", "count": "Book Count"},
                        color="star_rating",
                        color_continuous_scale="YlOrBr",
                    )
                    apply_chart_theme(fig_stars, height=350)
                    st.plotly_chart(fig_stars, alt="Bar chart of book counts per star rating")

            with col_r2:
                with st.container(border=True):
                    st.markdown("##### Inventory Availability Distribution")
                    avail_dist = analyzer.get_availability_distribution()
                    fig_av = px.pie(
                        avail_dist,
                        names="availability",
                        values="count",
                        hole=0.45,
                        color_discrete_sequence=["#10b981", "#ef4444", "#94a3b8"],
                    )
                    apply_chart_theme(fig_av, height=350)
                    st.plotly_chart(fig_av, alt="Pie chart of stock availability distribution")

            with st.container(border=True):
                st.markdown("##### Price Tier Segmentation & Rating Comparison")
                tier_col1, tier_col2 = st.columns(2)
                with tier_col1:
                    tiers_df = analyzer.get_price_tier_summary()
                    if not tiers_df.empty:
                        fig_tier = px.bar(
                            tiers_df,
                            x="tier",
                            y="book_count",
                            text="share_pct",
                            labels={"tier": "Price Tier", "book_count": "Books", "share_pct": "Share %"},
                            color="tier",
                            color_discrete_sequence=["#10b981", "#3b82f6", "#8b5cf6"],
                        )
                        fig_tier.update_traces(texttemplate="%{y} (%{text}%)", textposition="outside")
                        apply_chart_theme(fig_tier, height=330)
                        fig_tier.update_layout(showlegend=False)
                        st.plotly_chart(fig_tier, alt="Bar chart of catalog distribution across Budget, Mid-Range, and Premium price tiers")
                with tier_col2:
                    rp_summary = analyzer.get_rating_price_summary()
                    if not rp_summary.empty:
                        fig_rp = px.bar(
                            rp_summary,
                            x="star_rating",
                            y="avg_price",
                            text="avg_price",
                            labels={"star_rating": "Star Rating", "avg_price": "Average Price (£)"},
                            color="avg_price",
                            color_continuous_scale="Teal",
                        )
                        fig_rp.update_traces(texttemplate="£%{y:.2f}", textposition="outside")
                        apply_chart_theme(fig_rp, height=330)
                        st.plotly_chart(fig_rp, alt="Average book price grouped by star rating")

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
                    apply_chart_theme(fig_exp, height=430)
                    fig_exp.update_layout(yaxis=dict(autorange="reversed"))
                    st.plotly_chart(fig_exp, alt="Top 10 most expensive books")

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
                    apply_chart_theme(fig_aff, height=430)
                    fig_aff.update_layout(yaxis=dict(autorange="reversed"))
                    st.plotly_chart(fig_aff, alt="Top 10 most affordable books")

            with st.container(border=True):
                st.markdown("##### ⚠️ Low-Rated Books Analysis (1–2 Stars)")
                low_rated_df = analyzer.get_low_rated_books(threshold=2)
                if low_rated_df.empty:
                    st.success("No books with 2 stars or fewer in the current dataset.")
                else:
                    lr_c1, lr_c2 = st.columns([1, 3])
                    lr_c1.metric("Low-Rated Books (<= 2⭐)", f"{len(low_rated_df):,}")
                    lr_c2.metric("Average Price of Low-Rated", f"£{low_rated_df['price'].mean():.2f}")
                    st.dataframe(
                        low_rated_df,
                        hide_index=True,
                        column_config={
                            "title": "Book Title",
                            "category": "Category",
                            "price": st.column_config.NumberColumn("Price (£)", format="£%.2f"),
                            "star_rating": st.column_config.NumberColumn("Rating", format="%d ⭐"),
                            "availability": "Availability",
                        },
                        alt="Table of low-rated books with 1 or 2 stars",
                    )

        with v_tab4:
            with st.container(border=True):
                st.markdown("##### 📐 Descriptive Statistics (Numeric Distribution)")
                st.caption("Summary of central tendency, spread, and quartiles across all scraped books.")
                desc_df = analyzer.get_descriptive_statistics()
                if not desc_df.empty:
                    st.dataframe(desc_df, hide_index=True, alt="Descriptive statistics summary table")

            with st.container(border=True):
                st.markdown("##### 🎯 Category Positioning: Average Price vs. Average Rating")
                st.caption("Bubble size indicates category book volume; helps identify high-rated, competitively priced genres.")
                cat_scatter_df = analyzer.get_category_metrics()
                if not cat_scatter_df.empty:
                    fig_scatter = px.scatter(
                        cat_scatter_df,
                        x="avg_price",
                        y="avg_rating",
                        size="book_count",
                        color="book_count",
                        hover_name="category",
                        labels={
                            "avg_price": "Average Category Price (£)",
                            "avg_rating": "Average Star Rating (1–5)",
                            "book_count": "Books in Category",
                        },
                        color_continuous_scale="Viridis",
                    )
                    apply_chart_theme(fig_scatter, height=380)
                    st.plotly_chart(fig_scatter, alt="Scatter plot of category average price versus average star rating")

            with st.container(border=True):
                st.markdown("##### 🗂️ Complete Category Metrics Breakdown")
                st.dataframe(
                    cat_scatter_df,
                    hide_index=True,
                    column_config={
                        "category": "Category",
                        "book_count": st.column_config.NumberColumn("Books", format="%d"),
                        "avg_price": st.column_config.NumberColumn("Avg Price (£)", format="£%.2f"),
                        "min_price": st.column_config.NumberColumn("Min Price (£)", format="£%.2f"),
                        "max_price": st.column_config.NumberColumn("Max Price (£)", format="£%.2f"),
                        "avg_rating": st.column_config.NumberColumn("Avg Rating", format="%.2f ⭐"),
                    },
                    alt="Complete category-level metrics table",
                )


# ---------------------------------------------------------
# VIEW 4: Web Scraper Control
# ---------------------------------------------------------
elif nav == "⚡ Web Scraper Control":
    st.markdown("## ⚡ Live Web Scraper Control Center")
    st.markdown("Run real-time data collection from [Books to Scrape](https://books.toscrape.com/) with dynamic pagination discovery.")

    st.info(f"**Last Scraping Timestamp:** {last_scraped_ts} &nbsp;|&nbsp; **Records in Database:** {len(df):,}", icon="🕒")

    # Show outcome from previous run if available
    if st.session_state["last_scrape_summary"] is not None:
        last_res = st.session_state["last_scrape_summary"]
        if last_res.get("status") == "SUCCESS":
            st.success(
                f"Last run completed in **{last_res['elapsed_seconds']}s** — "
                f"**{last_res['successful_records']}** successful records saved, "
                f"**{last_res['failed_records']}** failed records.",
                title="Scrape Completed",
            )
        else:
            st.error(
                f"Previous scrape encountered an error: {last_res.get('error', 'Unknown error')}",
                title="Scrape Failed",
            )

    if st.session_state["is_scraping"]:
        st.warning("⏳ A scraping job is currently running. Please wait for it to complete.", icon="⏳")
    else:
        with st.container(border=True):
            st.markdown("### ⚙️ Scraper Configuration")

            with st.form("scraper_run_form"):
                scope = st.radio(
                    "Select Catalogue Scraping Scope:",
                    [
                        "Quick Test (1 page • 20 books)",
                        "Sample Batch (3 pages • 60 books)",
                        "Medium Batch (5 pages • 100 books)",
                        "Extended Batch (10 pages • 200 books)",
                        "Complete Catalogue (All discovered pages)",
                    ],
                    index=0,
                    key="scraper_scope_radio",
                )

                fetch_details = st.checkbox(
                    "Fetch Book Detail Pages (Retrieves Category, Description, Exact Stock, UPC)",
                    value=True,
                    key="scraper_fetch_details",
                    help="Visits each book's individual page. Uncheck for rapid catalogue-only scraping across all 50 pages.",
                )

                delay = st.slider(
                    "Polite Request Delay (seconds between HTTP requests)",
                    min_value=0.05,
                    max_value=1.5,
                    value=0.1,
                    step=0.05,
                    key="scraper_delay_slider",
                    help="Maintains respectful intervals between requests.",
                )

                st.caption(
                    "Tip: Fetching detail pages visits 20 individual book pages per catalogue page. "
                    "For Complete Catalogue (50 pages), unchecking detail pages finishes in ~15 seconds; "
                    "with detail pages enabled, 1,000+ requests take several minutes."
                )

                submit_scrape = st.form_submit_button("🚀 Start Web Scraper", width="stretch")

            if submit_scrape:
                if "1 page" in scope:
                    pages_limit = 1
                elif "3 pages" in scope:
                    pages_limit = 3
                elif "5 pages" in scope:
                    pages_limit = 5
                elif "10 pages" in scope:
                    pages_limit = 10
                else:
                    pages_limit = None

                st.session_state["is_scraping"] = True
                st.session_state["last_scrape_summary"] = None

                progress_bar = st.progress(0.0)
                status_box = st.empty()
                m_cols = st.columns(3)
                p_met = m_cols[0].empty()
                s_met = m_cols[1].empty()
                f_met = m_cols[2].empty()

                def update_cb(curr_p: int, tot_p: int, count: int, msg: str):
                    denom = max(1, pages_limit if pages_limit is not None else tot_p)
                    pct = min(1.0, curr_p / denom)
                    progress_bar.progress(pct)
                    status_box.info(f"🔄 {msg}")
                    p_met.metric("Catalogue Pages", f"{curr_p} / {pages_limit or tot_p}")
                    s_met.metric("Books Collected", f"{count}")
                    f_met.metric("Detail Enrichment", "Enabled" if fetch_details else "Skipped")

                scraper = BookScraper(delay_seconds=delay)

                try:
                    raw_books, summary = scraper.scrape_catalogue(
                        max_pages=pages_limit,
                        fetch_details=fetch_details,
                        progress_callback=update_cb,
                    )

                    status_box.info("🧹 Cleaning and validating scraped records...")
                    clean_df = clean_books_dataset(raw_books)

                    os.makedirs(os.path.dirname(RAW_CSV_PATH), exist_ok=True)
                    pd.DataFrame(raw_books).to_csv(RAW_CSV_PATH, index=False)

                    saved = db.save_books(clean_df)
                    failed_records = int(summary.get("failed_records", 0))

                    db.log_scraping_run(
                        pages_scraped=summary["pages_scraped"],
                        books_scraped=saved,
                        duration_seconds=summary["elapsed_seconds"],
                        status="SUCCESS",
                        details=f"Scope: {scope}, Details: {fetch_details}, Failed: {failed_records}",
                    )
                    db.export_to_csv(CLEAN_CSV_PATH)

                    # Clear cached data so all dashboard views immediately reflect the fresh dataset
                    refresh_cached_data()

                    progress_bar.progress(1.0)
                    p_met.metric("Pages Scraped", f"{summary['pages_scraped']}")
                    s_met.metric("Successful Records", f"{saved}")
                    f_met.metric("Failed Records", f"{failed_records}")
                    status_box.success(
                        f"🎉 Scraping run finished! Saved {saved} cleaned records "
                        f"({failed_records} failed) in {summary['elapsed_seconds']}s."
                    )

                    st.session_state["last_scrape_summary"] = {
                        "status": "SUCCESS",
                        "successful_records": saved,
                        "failed_records": failed_records,
                        "elapsed_seconds": summary["elapsed_seconds"],
                    }
                    st.balloons()

                except Exception as e:
                    status_box.error(f"❌ Scraping failed: {e}")
                    db.log_scraping_run(0, 0, 0.0, "FAILED", str(e))
                    refresh_cached_data()
                    st.session_state["last_scrape_summary"] = {
                        "status": "FAILED",
                        "error": str(e),
                    }
                finally:
                    scraper.close()
                    st.session_state["is_scraping"] = False


# ---------------------------------------------------------
# VIEW 5: Dataset & Exports
# ---------------------------------------------------------
elif nav == "💾 Dataset & Exports":
    st.markdown("## 💾 Dataset Management & Exports")
    st.markdown("Inspect raw vs. cleaned data tables, check SQLite database statistics, and download CSV files.")

    c_stat1, c_stat2, c_stat3 = st.columns(3)
    c_stat1.metric("SQLite Database Records", f"{len(df):,}")
    c_stat2.metric("Unique Categories", f"{df['category'].nunique() if not df.empty else 0}")
    c_stat3.metric("Logged Scrape Runs", f"{len(runs_df):,}")

    t1, t2, t3 = st.tabs(["✨ Cleaned Dataset", "📝 Raw Data Snapshot", "🗄️ Database Audit Log"])

    with t1:
        if df.empty:
            st.info("No cleaned dataset available yet.")
        else:
            st.markdown(f"**Cleaned Dataset Shape:** `{df.shape[0]} rows` × `{df.shape[1]} columns`")

            csv_bytes = df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Cleaned Dataset (CSV)",
                data=csv_bytes,
                file_name="books_cleaned.csv",
                mime="text/csv",
                key="download_cleaned_csv",
                width="stretch",
            )
            st.dataframe(df, hide_index=True, alt="Cleaned books dataset preview")

    with t2:
        if os.path.exists(RAW_CSV_PATH):
            raw_df = pd.read_csv(RAW_CSV_PATH)
            st.markdown(f"**Raw Snapshot Shape:** `{raw_df.shape[0]} rows` × `{raw_df.shape[1]} columns`")

            raw_bytes = raw_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Download Raw Dataset (CSV)",
                data=raw_bytes,
                file_name="books_raw.csv",
                mime="text/csv",
                key="download_raw_csv",
                width="stretch",
            )
            st.dataframe(raw_df, hide_index=True, alt="Raw scraped dataset preview")
        else:
            st.info("No raw snapshot CSV found yet. Run a scrape to generate one.")

    with t3:
        st.markdown("##### Scraping Session Audit Log (`scraping_runs` table)")
        if not runs_df.empty:
            st.dataframe(runs_df, hide_index=True, alt="SQLite scraping runs audit log")
        else:
            st.info("No scraping runs recorded yet.")
