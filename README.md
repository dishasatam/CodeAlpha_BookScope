# 📚 BookScope – Book Data Scraping & Intelligence Dashboard

[![Live Demo](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://dishasatam-codealpha-bookscope-app-edarmv.streamlit.app/)
[![GitHub Actions CI](https://github.com/dishasatam/CodeAlpha_BookScope/actions/workflows/ci.yml/badge.svg)](https://github.com/dishasatam/CodeAlpha_BookScope/actions)
[![Python Version](https://img.shields.io/badge/Python-3.14%2B-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![Parsing](https://img.shields.io/badge/Parsing-BeautifulSoup4-4B8BBE.svg)](https://www.crummy.com/software/BeautifulSoup/)
[![Database](https://img.shields.io/badge/Database-SQLite3-003B57.svg)](https://www.sqlite.org/)

> 🚀 **Live Interactive Scraper & Dashboard (Streamlit Cloud):** **[https://dishasatam-codealpha-bookscope-app-edarmv.streamlit.app/](https://dishasatam-codealpha-bookscope-app-edarmv.streamlit.app/)**
> 📊 **Interactive Market Intelligence Report (GitHub Pages):** **[https://dishasatam.github.io/CodeAlpha_BookScope/](https://dishasatam.github.io/CodeAlpha_BookScope/)**

An end-to-end web scraping, data engineering, and interactive business intelligence dashboard built for the **CodeAlpha Data Analytics Internship (Task 1: Web Scraping)**.

---

## 📑 Table of Contents
1. [Project Overview](#1-project-overview)
2. [Internship Task Details](#2-internship-task-details)
3. [Problem Statement](#3-problem-statement)
4. [Objectives](#4-objectives)
5. [Technology Stack](#5-technology-stack)
6. [Data Source & Ethics](#6-data-source--ethics)
7. [Scraping Methodology & Technical Mechanics](#7-scraping-methodology--technical-mechanics)
8. [Project Architecture & Communication Flow](#8-project-architecture--communication-flow)
9. [Project Folder Structure](#9-project-folder-structure)
10. [Installation & Setup Instructions](#10-installation--setup-instructions)
11. [Execution Instructions](#11-execution-instructions)
12. [Dataset Description & Schema](#12-dataset-description--schema)
13. [Dashboard Features & UI Walkthrough](#13-dashboard-features--ui-walkthrough)
14. [Screenshots](#14-screenshots)
15. [Automated Testing & Quality Verification](#15-automated-testing--quality-verification)
16. [Limitations](#16-limitations)
17. [Future Improvements](#17-future-improvements)
18. [Internship Video Recording Guide](#18-internship-video-recording-guide)
19. [Author & Acknowledgments](#19-author--acknowledgments)

---

## 1. Project Overview

**BookScope** is an automated web scraper and interactive analytics application that collects, cleans, validates, structures, and visualizes book market data from [Books to Scrape](https://books.toscrape.com/). 

The platform transforms raw HTML pages across multi-page catalogues into high-value structured datasets stored in an **SQLite** relational database and exported to **CSV** format. It features a modern **Streamlit** executive dashboard with interactive **Plotly** visualizations, dynamic multi-attribute book filtering, live scraping controls, and automated audit tracking.

---

## 2. Internship Task Details

* **Organization:** CodeAlpha
* **Track:** Data Analytics Internship
* **Task:** Task 1 – Web Scraping
* **Repository Name:** `CodeAlpha_BookScope`
* **Status:** Complete & Production-Ready

---

## 3. Problem Statement

E-commerce and publishing analysts require real-time visibility into book pricing distributions, category supply levels, customer rating patterns, and inventory availability across competitive catalogues. Manual observation is slow, error-prone, and cannot scale across dozens of pagination pages. 

BookScope solves this by providing:
1. Automated web extraction that traverses pagination dynamically without hardcoding page counts.
2. Robust data cleaning pipelines that resolve truncated titles, unstandardized currency strings, missing descriptions, and duplicate URLs.
3. An accessible interactive dashboard that enables analysts to explore data, query price distributions, and download clean datasets without writing SQL queries.

---

## 4. Objectives

- **Automated Web Scraping:** Navigate multi-page catalogues and book detail pages using Python `requests` and `BeautifulSoup4`.
- **Dynamic Pagination:** Auto-discover the total number of pages and follow `next` page links dynamically.
- **Data Engineering:** Normalize prices into numeric floats, ratings into integers (1–5), extract stock counts, and filter duplicates.
- **Relational Storage:** Store data in SQLite (`books.db`) with unique URL constraints for idempotent upserts.
- **Business Intelligence:** Compute statistical KPIs, category metrics, price extremes, and rating distributions.
- **Interactive UI:** Deliver an intuitive Streamlit interface featuring Plotly charts, live scraping controls, and dataset exports.

---

## 5. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Language** | Python 3.14+ | Core programming runtime |
| **HTTP Requests** | Requests 2.34+ | Session pooling, polite intervals, resilient retries |
| **HTML Parsing** | BeautifulSoup4 4.15+ | DOM tree navigation, CSS selector extraction |
| **Data Processing** | Pandas 3.1+ | Data cleaning, typing, deduplication, CSV serialization |
| **Relational Database**| SQLite3 | Persistent storage, B-Tree indexing, idempotent upsert |
| **Dashboard UI** | Streamlit 1.67+ | Responsive multi-view analytics web application |
| **Visualizations** | Plotly 7.2+ | Interactive charts (bars, histograms, donuts) |
| **Unit Testing** | Unittest + AppTest | 44 automated unit, UI, & integration test cases |

---

## 6. Data Source & Ethics

* **Primary Website:** [https://books.toscrape.com/](https://books.toscrape.com/)
* **Purpose:** A publicly accessible sandbox website specifically created for practicing web scraping.
* **Ethics & Good Citizenship:**
  - `robots.txt` policy checked (no restrictions).
  - Polite delays (0.2s–0.5s) between requests to prevent server strain.
  - Custom User-Agent header identifying the request origin.
  - Zero bypass of CAPTCHA, paywalls, or authentication mechanisms.
  - Transparent timestamps marking when records were captured.

---

## 7. Scraping Methodology & Technical Mechanics

### How HTML Parsing Works (For Beginners)

1. **How HTML Elements Are Identified:**
   - A webpage is built from nested HTML elements. A book card is represented by an `<article class="product_pod">` container.
   - Inside each container, child tags hold specific data points: `<h3>` holds the title, `<p class="price_color">` holds the price, and `<p class="star-rating">` holds the rating class.

2. **How CSS Selectors Work:**
   - `article.product_pod`: Selects all `<article>` tags having class `product_pod`.
   - `h3 a[title]`: Selects the `<a>` tag inside `<h3>` and extracts its `title` attribute.
   - Visible title text is truncated (`A Light in the ...`), but the full unabbreviated title is safely stored in the `title` attribute.
   - `table.table-striped tr`: Selects rows in the specification table on detail pages.

3. **How BeautifulSoup Extracts Data:**
   - `BeautifulSoup(html, "html.parser")` builds a navigable parse tree.
   - `.select_one("p.price_color").get_text()` extracts `£51.77`.
   - `.get("href")` extracts relative links, which are resolved to absolute URLs via `urllib.parse.urljoin()`.

4. **How Dynamic Pagination Works:**
   - Instead of hardcoding 50 pages, the scraper inspects `<ul class="pager"><li class="current">Page 1 of 50</li></ul>`.
   - A regex `Page\s+(\d+)\s+of\s+(\d+)` extracts the current page (`1`) and total pages (`50`).
   - The `<li class="next"><a href="...">` link is extracted and joined with the base URL. When on page 50, the `next` link is absent, naturally terminating the scraping loop.

---

## 8. Project Architecture & Communication Flow

```mermaid
flowchart TD
    A["Target Website<br>(books.toscrape.com)"] -->|HTTP GET Requests| B["Scraper Module<br>(scraper/scraper.py)"]
    B -->|HTML Response| C["Parser Module<br>(scraper/parser.py)"]
    B -->|Pager HTML| D["Pagination Module<br>(scraper/pagination.py)"]
    D -->|Next URL| B
    
    C -->|Raw Dictionaries| E["Cleaning & Validation<br>(utils/cleaning.py)"]
    E -->|Cleaned DataFrame| F[("SQLite Database<br>(data/books.db)")]
    E -->|CSV Serializer| G["Processed CSV<br>(data/processed/)"]
    
    F -->|SQL Queries| H["Analysis Engine<br>(analysis/analysis.py)"]
    H -->|Metrics & KPIs| I["Streamlit Dashboard<br>(app.py)"]
    I -->|Plotly Visuals| J["End User / Analyst"]
```

---

## 9. Project Folder Structure

```text
BookScope/
├── app.py                       # Main interactive Streamlit dashboard application
├── requirements.txt             # Project dependencies and pinned versions
├── README.md                    # Comprehensive project documentation
├── .gitignore                   # Git exclusion rules (virtualenv, databases, caches)
│
├── scraper/                     # Web Scraping Subsystem
│   ├── __init__.py
│   ├── scraper.py               # HTTP session manager, retries, delay, pagination loop
│   ├── parser.py                # BeautifulSoup HTML extraction for cards and details
│   └── pagination.py            # Dynamic page count & next-page discovery
│
├── data/                        # Data Storage
│   ├── raw/                     # Raw scraped data snapshots (books_raw.csv)
│   ├── processed/               # Cleaned & normalized datasets (books_cleaned.csv)
│   └── books.db                 # SQLite database with indexes and run audit logs
│
├── analysis/                    # Analytics & Statistical Engine
│   ├── __init__.py
│   └── analysis.py              # KPI calculations, aggregations, and multi-filters
│
├── database/                    # Persistence Management
│   ├── __init__.py
│   └── db_manager.py            # SQLite schema migrations, idempotent upserts, queries
│
├── utils/                       # Data Pipeline Utilities
│   ├── __init__.py
│   ├── cleaning.py              # Pandas cleaning pipeline, text normalization, types
│   └── validators.py            # URL validation, price/rating boundary checks
│
├── tests/                       # Automated Test Suite (38 Tests)
│   ├── __init__.py
│   ├── test_parser.py           # Parser unit tests
│   ├── test_pagination.py       # Pagination discovery unit tests
│   ├── test_cleaning.py         # Cleaning & validator tests
│   ├── test_database.py         # SQLite CRUD & upsert tests
│   ├── test_analysis.py         # Analytics KPI tests
│   └── test_e2e_pipeline.py     # End-to-end integration verification
│
└── screenshots/                 # Application screenshots for portfolio demonstration
```

---

## 10. Installation & Setup Instructions

### Prerequisites
- Python 3.10+ installed (Verified on Python 3.14.7).
- Git installed.
- VS Code (recommended).

### Step-by-Step Installation in VS Code Terminal

1. **Clone or Open the Project Directory:**
   ```powershell
   cd d:\CodeAlpha\BookScrape
   ```

2. **Create a Virtual Environment:**
   ```powershell
   python -m venv .venv
   ```

3. **Activate the Virtual Environment:**
   - **Windows (PowerShell):**
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Windows (Command Prompt):**
     ```cmd
     .\.venv\Scripts\activate.bat
     ```
   - **macOS / Linux:**
     ```bash
     source .venv/bin/activate
     ```

4. **Install Dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

---

## 11. Execution Instructions

### A. Run Automated Tests
Verify all 38 tests before running the application:
```powershell
python -m unittest discover tests
```

### B. Launch the Streamlit Dashboard
```powershell
streamlit run app.py
```
After running, Streamlit will open automatically in your default browser at:
`http://localhost:8501`

---

## 12. Dataset Description & Schema

The cleaned dataset consists of the following standardized fields:

| Field | Data Type | Description | Example |
|---|---|---|---|
| `title` | TEXT | Unabbreviated book title | *"A Light in the Attic"* |
| `category` | TEXT | Book genre / department | *"Poetry"* |
| `price` | REAL | Price in GBP (£) as numeric float | `51.77` |
| `star_rating` | INTEGER | Rating scale from 1 to 5 | `3` |
| `availability`| TEXT | Normalized availability status | *"In Stock"* |
| `in_stock` | BOOLEAN | Boolean flag (True = Available) | `True` |
| `stock_quantity` | INTEGER | Verified inventory units on hand | `22` |
| `product_url` | TEXT | Absolute canonical product URL (Unique Key) | `https://books.toscrape.com/catalogue/...` |
| `image_url` | TEXT | Absolute URL to book cover image | `https://books.toscrape.com/media/...` |
| `description` | TEXT | Complete book synopsis / blurb | *"It's hard to imagine a world without..."* |
| `upc` | TEXT | Universal Product Code / Barcode hash | `"a897fe39b1053632"` |
| `price_raw` | TEXT | Original scraped currency string | `"£51.77"` |
| `star_rating_raw` | TEXT | Original written rating string | `"Three"` |
| `source_url` | TEXT | Origin catalogue page | `"https://books.toscrape.com/"` |
| `scraped_at` | TEXT | UTC timestamp of collection | `"2026-11-28T06:23:40Z"` |

---

## 13. Dashboard Features & UI Walkthrough

The **BookScope** dashboard provides five specialized modules:

1. **📊 Executive Overview & KPIs:**
   - 4 KPI metric cards displaying Total Books, Total Categories, Average Price (£), Average Rating, and In-Stock availability.
   - Last dataset scraping timestamp in the hero header and sidebar.
   - Interactive horizontal bar chart ranking top categories by volume.
   - Star rating distribution donut chart.
   - Quick-reference tables for top 5 most expensive and top 5 most affordable books.

2. **🔍 Book Explorer:**
   - Substring search bar across book titles.
   - Multi-select genre filter & star ratings filter.
   - Price slider (£) and availability segmented filter (`All` / `In Stock` / `Out of Stock`).
   - Interactive data table with formatted currency and links.
   - Deep inspection card displaying cover art, UPC, synopsis, and stock units.

3. **📈 Visual Analytics:**
   - Category-wise book count and average price charts.
   - Price distribution across top categories (Box Plot).
   - Price distribution histogram with box plot overlay.
   - Star rating breakdown and average price by rating charts.
   - Stock availability donut chart.
   - Top 10 most expensive/affordable rankings and Low-Rated Books (1–2 Stars) analysis.

4. **⚡ Scraping Control Center:**
   - Configurable scrape scope: Quick Test (1 page), Sample (3 pages), Medium (5 pages), Extended (10 pages), or Complete Catalogue (50 pages).
   - Detail page enrichment toggle and polite request delay slider (0.05s to 1.5s).
   - Real-time progress bar with Successful & Failed record counters.
   - Concurrency guard preventing duplicate concurrent runs.

5. **💾 Dataset Management & Exports:**
   - Interactive preview of processed dataset with one-click CSV download.
   - Raw dataset snapshot viewer.
   - SQLite execution audit history table showing past run durations and status.

---

## 14. Screenshots

> *Add application screenshots in `screenshots/` to showcase your submission.*

- **Dashboard Overview:** `screenshots/dashboard_overview.png`
- **Book Explorer & Search:** `screenshots/book_explorer.png`
- **Visual Analytics:** `screenshots/visual_analytics.png`
- **Scraping Control Center:** `screenshots/scraping_control.png`

---

## 15. Automated Testing & Quality Verification

BookScope features a complete unit and integration test suite using Python's built-in `unittest` framework:

```text
tests/
├── test_parser.py         # 5 tests: rating mapping, regex stock count, card/detail parsing
├── test_pagination.py     # 4 tests: page-1 next link, middle page, terminal page, missing pager
├── test_cleaning.py       # 6 tests: price stripping, text unescape, category title, validators
├── test_database.py       # 5 tests: schema migration, idempotent upsert, queries, CSV export
├── test_analysis.py       # 8 tests: KPI calculations, distributions, multi-criteria filtering
├── test_app.py            # 5 tests: Streamlit AppTest UI & filter verification across all 5 views
└── test_e2e_pipeline.py   # 11 tests: live HTTP connection, end-to-end integration integrity
```

Execute all tests:
```powershell
python -m unittest discover tests
```
**Test Results:**
```text
Ran 44 tests in 10.450s
OK (All tests passed with 0 errors and 0 failures)
```

---

## 16. Limitations

- **Sandbox Scope:** Built specifically for `books.toscrape.com`; different e-commerce layouts require custom HTML selectors.
- **Single-Threaded Delays:** Scrapes sequentially with polite intervals to respect server load, rather than asynchronous concurrency.
- **Static HTML:** Does not execute client-side JavaScript (not needed for `books.toscrape.com`, which serves server-rendered HTML).

---

## 17. Future Improvements

- **Scheduled Scrapes:** Implement automated weekly cron scraping jobs using GitHub Actions.
- **Export Formats:** Add Parquet and Excel (`.xlsx`) export options alongside CSV.
- **Price Trend Tracking:** Track historic price fluctuations over multiple collection dates.
- **Sentiment Analysis:** Run NLP sentiment analysis on book synopses.

---

## 18. Internship Video Recording Guide

When recording your project walkthrough video for CodeAlpha:

1. **Introduction (30s):**
   - Introduce yourself and mention the internship: *"CodeAlpha Data Analytics Internship – Task 1: Web Scraping"*.
   - State the project title: **BookScope**.
2. **Architecture & Code Highlights (60s):**
   - Show the VS Code folder structure (`scraper/`, `database/`, `utils/`, `analysis/`, `app.py`).
   - Mention how `BeautifulSoup` extracts fields and how `urllib.parse.urljoin` handles relative URLs.
   - Run the automated tests (`python -m unittest discover tests`) to demonstrate quality assurance.
3. **Dashboard Demonstration (90s):**
   - Open Streamlit: Show the **Overview KPIs** and Plotly charts.
   - Demonstrate the **Book Explorer**: Search for a title, adjust the price slider, and inspect a book's synopsis.
   - Demonstrate the **Scraping Control Center**: Show how pagination is discovered dynamically.
   - Download the clean CSV from the **Dataset Management** tab.
4. **Conclusion (30s):**
   - Summarize key learnings: HTML parsing, data cleaning, SQLite persistence, and Streamlit visualization.

---

## 19. Author & Acknowledgments

- **Intern / Developer:** CodeAlpha Data Analytics Intern
- **Task:** Task 1 – Web Scraping (BookScope)
- **Practice Website:** [Books to Scrape](https://books.toscrape.com/)
- **Organization:** [CodeAlpha](https://www.codealpha.tech/)
