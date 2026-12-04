"""
SQLite database builder and SQL query runner for Commerce360.

Loads cleaned transactions, cancelled transactions, and RFM segments into
data/processed/commerce360.db with indexes, parses sql/analysis_queries.sql,
executes every analytical query, and saves verification results.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Optional

import pandas as pd

from src.data_loader import PROCESSED_DATA_DIR

DB_PATH = PROCESSED_DATA_DIR / "commerce360.db"
SQL_FILE_PATH = Path(__file__).resolve().parent.parent / "sql" / "analysis_queries.sql"
REPORTS_DIR = Path(__file__).resolve().parent.parent / "outputs" / "reports"


def build_sqlite_database(
    cleaned_df: pd.DataFrame,
    cancelled_df: Optional[pd.DataFrame] = None,
    rfm_df: Optional[pd.DataFrame] = None,
    db_path: Path = DB_PATH,
) -> Path:
    """Create or replace SQLite tables and indexes for analytical querying."""
    db_path.parent.mkdir(parents=True, exist_ok=True)

    tx_df = cleaned_df.copy()
    tx_df["InvoiceDate"] = tx_df["InvoiceDate"].astype(str)
    tx_df["HasCustomerID"] = tx_df["HasCustomerID"].astype(int)

    with sqlite3.connect(db_path) as conn:
        tx_df.to_sql("transactions", conn, if_exists="replace", index=False)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_tx_invoice ON transactions (Invoice);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tx_stock ON transactions (StockCode);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tx_customer ON transactions (CustomerID);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tx_country ON transactions (Country);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tx_yearmonth ON transactions (YearMonth);")

        if cancelled_df is not None and not cancelled_df.empty:
            canc = cancelled_df.copy()
            canc["InvoiceDate"] = canc["InvoiceDate"].astype(str)
            canc.to_sql("cancelled_transactions", conn, if_exists="replace", index=False)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_canc_country ON cancelled_transactions (Country);")
        else:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS cancelled_transactions (
                    Invoice TEXT, StockCode TEXT, Description TEXT,
                    Quantity REAL, UnitPrice REAL, Revenue REAL,
                    InvoiceDate TEXT, Country TEXT
                );
                """
            )

        if rfm_df is not None and not rfm_df.empty:
            rfm_df.to_sql("rfm_segments", conn, if_exists="replace", index=False)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_rfm_segment ON rfm_segments (Segment);")

        conn.commit()
    conn.close()

    return db_path


def parse_sql_queries(sql_path: Path = SQL_FILE_PATH) -> list[dict[str, str]]:
    """Parse '-- Query N: ...' blocks from analysis_queries.sql."""
    content = sql_path.read_text(encoding="utf-8")
    pattern = re.compile(r"(--\s*Query\s*\d+:.*?)(?=--\s*Query\s*\d+:|\Z)", re.DOTALL)
    matches = pattern.findall(content)

    queries: list[dict[str, str]] = []
    for block in matches:
        lines = [line for line in block.strip().splitlines()]
        title_line = lines[0].lstrip("- ").strip()
        sql_body = "\n".join(lines[1:]).strip()
        if sql_body:
            queries.append({"title": title_line, "sql": sql_body})
    return queries


def execute_all_queries(
    db_path: Path = DB_PATH,
    sql_path: Path = SQL_FILE_PATH,
    save_report: bool = True,
) -> list[dict[str, object]]:
    """Execute all queries in sql/analysis_queries.sql against SQLite and return results."""
    queries = parse_sql_queries(sql_path)
    results: list[dict[str, object]] = []

    with sqlite3.connect(db_path) as conn:
        for q in queries:
            df = pd.read_sql_query(q["sql"], conn)
            results.append({"title": q["title"], "sql": q["sql"], "result": df})
    conn.close()

    if save_report:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        report_path = REPORTS_DIR / "sql_query_outputs.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("# Commerce360 – Executed SQL Query Outputs\n\n")
            for item in results:
                f.write(f"## {item['title']}\n\n")
                res_df: pd.DataFrame = item["result"]  # type: ignore[assignment]
                f.write(res_df.to_markdown(index=False))
                f.write("\n\n")

    return results
