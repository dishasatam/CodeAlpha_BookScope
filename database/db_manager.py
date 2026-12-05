"""
BookScope - SQLite Database Manager
Handles schema initialization, idempotent record insertion, queries,
scraping run history tracking, and CSV exports.
"""

import os
import sqlite3
import logging
from typing import List, Dict, Any, Optional, Union
import pandas as pd

logger = logging.getLogger("BookScope.Database")

DEFAULT_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data",
    "books.db"
)


class DatabaseManager:
    """
    Manages SQLite database connections, schema migrations, and queries for BookScope.
    """

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._memory_conn: Optional[sqlite3.Connection] = None

        if self.db_path == ":memory:":
            # Keep a persistent connection for in-memory testing
            self._memory_conn = sqlite3.connect(":memory:")
            self._memory_conn.row_factory = sqlite3.Row
        else:
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        """
        Creates and returns a connection with Row factory enabled.
        Reuses persistent connection for in-memory databases.
        """
        if self._memory_conn is not None:
            return self._memory_conn
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """
        Initializes SQLite tables and performance indexes if they don't exist.
        """
        create_books_table = """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL DEFAULT 'General',
            price REAL NOT NULL,
            star_rating INTEGER,
            availability TEXT,
            in_stock INTEGER DEFAULT 1,
            stock_quantity INTEGER,
            product_url TEXT UNIQUE NOT NULL,
            image_url TEXT,
            description TEXT,
            upc TEXT,
            price_raw TEXT,
            star_rating_raw TEXT,
            source_url TEXT,
            scraped_at TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """

        create_runs_table = """
        CREATE TABLE IF NOT EXISTS scraping_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pages_scraped INTEGER NOT NULL,
            books_scraped INTEGER NOT NULL,
            duration_seconds REAL NOT NULL,
            status TEXT NOT NULL,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """

        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_books_category ON books(category);",
            "CREATE INDEX IF NOT EXISTS idx_books_price ON books(price);",
            "CREATE INDEX IF NOT EXISTS idx_books_star_rating ON books(star_rating);",
            "CREATE INDEX IF NOT EXISTS idx_books_product_url ON books(product_url);",
        ]

        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(create_books_table)
            cursor.execute(create_runs_table)
            for idx_sql in indexes:
                cursor.execute(idx_sql)
            conn.commit()
            logger.info(f"Database schema initialized at {self.db_path}")
        finally:
            if self._memory_conn is None:
                conn.close()

    def save_books(self, df_or_records: Union[pd.DataFrame, List[Dict[str, Any]]]) -> int:
        """
        Inserts or replaces books into the SQLite database.
        Uses ON CONFLICT(product_url) DO UPDATE to ensure idempotency.
        """
        if isinstance(df_or_records, list):
            df = pd.DataFrame(df_or_records)
        else:
            df = df_or_records.copy()

        if df.empty:
            logger.warning("Empty records provided to save_books.")
            return 0

        expected_cols = [
            "title", "category", "price", "star_rating", "availability",
            "in_stock", "stock_quantity", "product_url", "image_url",
            "description", "upc", "price_raw", "star_rating_raw",
            "source_url", "scraped_at"
        ]

        for col in expected_cols:
            if col not in df.columns:
                df[col] = None

        if "in_stock" in df.columns:
            df["in_stock"] = df["in_stock"].apply(lambda x: 1 if (pd.notna(x) and bool(x)) else 0)

        # Coerce integer columns cleanly so NaNs become None instead of float('nan')
        for int_col in ("star_rating", "stock_quantity"):
            df[int_col] = pd.to_numeric(df[int_col], errors="coerce").apply(
                lambda x: int(x) if pd.notna(x) else None
            )

        df["price"] = pd.to_numeric(df["price"], errors="coerce")
        df = df.dropna(subset=["title", "product_url", "price"])

        # Replace any remaining NaN/NaT with Python None for clean SQLite NULL storage
        clean_subset = df[expected_cols].astype(object).where(pd.notnull(df[expected_cols]), None)
        records = clean_subset.to_dict(orient="records")

        if not records:
            return 0

        insert_sql = """
        INSERT INTO books (
            title, category, price, star_rating, availability,
            in_stock, stock_quantity, product_url, image_url,
            description, upc, price_raw, star_rating_raw,
            source_url, scraped_at
        ) VALUES (
            :title, :category, :price, :star_rating, :availability,
            :in_stock, :stock_quantity, :product_url, :image_url,
            :description, :upc, :price_raw, :star_rating_raw,
            :source_url, :scraped_at
        )
        ON CONFLICT(product_url) DO UPDATE SET
            title=excluded.title,
            category=excluded.category,
            price=excluded.price,
            star_rating=excluded.star_rating,
            availability=excluded.availability,
            in_stock=excluded.in_stock,
            stock_quantity=excluded.stock_quantity,
            image_url=excluded.image_url,
            description=excluded.description,
            upc=excluded.upc,
            price_raw=excluded.price_raw,
            star_rating_raw=excluded.star_rating_raw,
            source_url=excluded.source_url,
            scraped_at=excluded.scraped_at;
        """

        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.executemany(insert_sql, records)
            conn.commit()
            logger.info(f"Successfully saved {len(records)} books into {self.db_path}")
        finally:
            if self._memory_conn is None:
                conn.close()

        return len(records)

    def log_scraping_run(
        self,
        pages_scraped: int,
        books_scraped: int,
        duration_seconds: float,
        status: str = "COMPLETED",
        details: str = ""
    ) -> int:
        """
        Records a scraping execution in the scraping_runs audit table.
        """
        sql = """
        INSERT INTO scraping_runs (pages_scraped, books_scraped, duration_seconds, status, details)
        VALUES (?, ?, ?, ?, ?)
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, (pages_scraped, books_scraped, duration_seconds, status, details))
            conn.commit()
            return cursor.lastrowid
        finally:
            if self._memory_conn is None:
                conn.close()

    def get_all_books(self) -> pd.DataFrame:
        """
        Retrieves all books from the database as a Pandas DataFrame.
        """
        conn = self.get_connection()
        try:
            query = "SELECT * FROM books ORDER BY id ASC"
            df = pd.read_sql_query(query, conn)
            if not df.empty:
                if "in_stock" in df.columns:
                    df["in_stock"] = df["in_stock"].fillna(0).astype(bool)
                if "price" in df.columns:
                    df["price"] = pd.to_numeric(df["price"], errors="coerce")
                if "star_rating" in df.columns:
                    df["star_rating"] = pd.to_numeric(df["star_rating"], errors="coerce")
                if "stock_quantity" in df.columns:
                    df["stock_quantity"] = pd.to_numeric(df["stock_quantity"], errors="coerce")
            return df
        finally:
            if self._memory_conn is None:
                conn.close()

    def get_scraping_runs(self, limit: int = 50) -> pd.DataFrame:
        """
        Retrieves recent scraping runs from the audit table as a Pandas DataFrame.
        """
        conn = self.get_connection()
        try:
            query = "SELECT * FROM scraping_runs ORDER BY id DESC LIMIT ?"
            return pd.read_sql_query(query, conn, params=(limit,))
        finally:
            if self._memory_conn is None:
                conn.close()

    def get_book_count(self) -> int:
        """
        Returns the total number of books currently stored in the database.
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM books")
            return cursor.fetchone()[0]
        finally:
            if self._memory_conn is None:
                conn.close()

    def get_categories_count(self) -> int:
        """
        Returns the number of unique categories in the database.
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(DISTINCT category) FROM books")
            return cursor.fetchone()[0]
        finally:
            if self._memory_conn is None:
                conn.close()

    def get_last_run(self) -> Optional[Dict[str, Any]]:
        """
        Returns details of the most recent scraping run.
        """
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM scraping_runs ORDER BY id DESC LIMIT 1")
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        finally:
            if self._memory_conn is None:
                conn.close()

    def export_to_csv(self, filepath: str) -> str:
        """
        Exports the entire books table to a CSV file.
        """
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        df = self.get_all_books()
        df.to_csv(filepath, index=False, encoding="utf-8")
        logger.info(f"Exported {len(df)} records to CSV: {filepath}")
        return os.path.abspath(filepath)

    def close(self) -> None:
        """
        Closes any persistent or cached database connections.
        """
        if self._memory_conn is not None:
            try:
                self._memory_conn.close()
            except Exception:
                pass
            self._memory_conn = None
