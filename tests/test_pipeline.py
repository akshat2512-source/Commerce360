"""
Automated validation tests for Commerce360 analytics pipeline.
Covers data cleaning rules, KPI definitions, RFM scoring, SQL queries, and empty-filter guards.
"""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

import pandas as pd

from src.customer_segmentation import compute_rfm_segmentation
from src.data_cleaning import clean_retail_data
from src.database import build_sqlite_database, execute_all_queries
from src.eda import (
    compute_customer_analysis,
    compute_monthly_trends,
    compute_overall_kpis,
    compute_product_performance,
)


def _sample_raw_df() -> pd.DataFrame:
    return pd.DataFrame([
        # Valid row 1
        {"Invoice": "536365", "StockCode": "85123A", "Description": "WHITE HANGING HEART", "Quantity": 6, "InvoiceDate": "2010-12-01 08:26:00", "Price": 2.55, "Customer ID": 17850.0, "Country": "United Kingdom"},
        # Exact duplicate of row 1 (must be removed)
        {"Invoice": "536365", "StockCode": "85123A", "Description": "WHITE HANGING HEART", "Quantity": 6, "InvoiceDate": "2010-12-01 08:26:00", "Price": 2.55, "Customer ID": 17850.0, "Country": "United Kingdom"},
        # Valid row 2 (same invoice, different product -> unique invoice count stays 1 for 536365)
        {"Invoice": "536365", "StockCode": "71053", "Description": "WHITE METAL LANTERN", "Quantity": 6, "InvoiceDate": "2010-12-01 08:26:00", "Price": 3.39, "Customer ID": 17850.0, "Country": "United Kingdom"},
        # Repeat customer second invoice
        {"Invoice": "536373", "StockCode": "85123A", "Description": "WHITE HANGING HEART", "Quantity": 2, "InvoiceDate": "2011-01-15 10:00:00", "Price": 2.55, "Customer ID": 17850.0, "Country": "United Kingdom"},
        # Cancelled invoice (C prefix -> excluded from sales, kept in cancelled_df)
        {"Invoice": "C536379", "StockCode": "D", "Description": "Discount", "Quantity": -1, "InvoiceDate": "2010-12-01 09:41:00", "Price": 27.50, "Customer ID": 14527.0, "Country": "United Kingdom"},
        # Invalid row (zero price)
        {"Invoice": "536380", "StockCode": "22086", "Description": None, "Quantity": 4, "InvoiceDate": "2010-12-01 10:00:00", "Price": 0.0, "Customer ID": 12345.0, "Country": "France"},
        # Valid anonymous customer (missing Customer ID, missing Description)
        {"Invoice": "536381", "StockCode": "22086", "Description": None, "Quantity": 10, "InvoiceDate": "2011-02-10 14:20:00", "Price": 1.50, "Customer ID": None, "Country": "Germany"},
    ])


def test_cleaning_and_kpis() -> None:
    raw = _sample_raw_df()
    cleaned, cancelled, summary = clean_retail_data(raw, save_outputs=False)

    assert summary.original_rows == 7
    assert summary.duplicate_rows_removed == 1
    assert summary.cancelled_transactions == 1
    assert summary.invalid_transactions_removed == 1
    assert summary.missing_customer_ids_in_valid == 1
    assert summary.final_valid_transactions == 4
    assert summary.final_valid_unique_invoices == 3

    kpis = compute_overall_kpis(cleaned)
    expected_rev = round(6 * 2.55 + 6 * 3.39 + 2 * 2.55 + 10 * 1.50, 2)
    assert kpis["total_revenue"] == expected_rev
    assert kpis["total_orders"] == 3
    assert kpis["unique_customers"] == 1
    assert kpis["average_order_value"] == round(expected_rev / 3, 2)


def test_empty_filter_safety() -> None:
    raw = _sample_raw_df()
    cleaned, _, _ = clean_retail_data(raw, save_outputs=False)
    empty = cleaned.iloc[0:0]

    assert compute_overall_kpis(empty)["total_revenue"] == 0.0
    assert compute_monthly_trends(empty).empty
    assert compute_product_performance(empty)["top_by_revenue"].empty
    assert compute_customer_analysis(empty)["summary"]["unique_customers"] == 0
    rfm_df, seg_df = compute_rfm_segmentation(empty)
    assert rfm_df.empty and seg_df.empty


def test_sqlite_and_queries() -> None:
    raw = _sample_raw_df()
    cleaned, cancelled, _ = clean_retail_data(raw, save_outputs=False)
    rfm_df, _ = compute_rfm_segmentation(cleaned)

    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "test.db"
        build_sqlite_database(cleaned, cancelled, rfm_df, db_path=db_path)
        results = execute_all_queries(db_path=db_path, save_report=False)
        assert len(results) >= 10
        # Query 1 matches Python KPI total_revenue
        q1_rev = float(results[0]["result"].iloc[0]["total_revenue"])
        assert q1_rev == compute_overall_kpis(cleaned)["total_revenue"]
