"""
Data cleaning and preprocessing pipeline for Commerce360.

Implements transparent, reproducible cleaning of the Online Retail II dataset:
- Tracks raw row/column counts and missing values per column
- Removes exact duplicate transaction records
- Parses InvoiceDate, Quantity, and Price -> UnitPrice
- Separates cancelled invoices (Invoice starting with 'C') for dedicated analysis
- Excludes non-positive Quantity / UnitPrice records from valid sales
- Handles missing Product Descriptions and retains valid anonymous transactions
  while flagging Customer ID availability for customer-level analyses
- Extracts calendar/time features and Revenue = Quantity * UnitPrice
- Saves cleaned data, cancelled transactions, and a JSON cleaning summary
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from src.data_loader import PROCESSED_DATA_DIR

OUTPUT_REPORTS_DIR = Path(__file__).resolve().parent.parent / "outputs" / "reports"


@dataclass
class CleaningSummary:
    original_rows: int
    original_columns: int
    missing_values_raw: dict[str, int]
    duplicate_rows_removed: int
    rows_after_deduplication: int
    cancelled_transactions: int
    cancelled_unique_invoices: int
    invalid_transactions_removed: int
    missing_descriptions_filled: int
    missing_customer_ids_raw: int
    missing_customer_ids_in_valid: int
    identified_customer_rows: int
    final_valid_transactions: int
    final_valid_unique_invoices: int
    final_unique_customers: int
    date_min: str
    date_max: str


def _format_customer_id(series: pd.Series) -> pd.Series:
    """Convert Customer ID values like 13085.0 into clean strings ('13085') or None."""
    numeric = pd.to_numeric(series, errors="coerce")
    formatted = pd.Series(pd.NA, index=series.index, dtype="object")
    valid_mask = numeric.notna()
    formatted.loc[valid_mask] = numeric.loc[valid_mask].astype(int).astype(str)
    return formatted


def clean_retail_data(
    raw_df: pd.DataFrame,
    save_outputs: bool = True,
    processed_dir: Path = PROCESSED_DATA_DIR,
    reports_dir: Path = OUTPUT_REPORTS_DIR,
) -> tuple[pd.DataFrame, pd.DataFrame, CleaningSummary]:
    """
    Clean raw Online Retail II transaction data and return:
        (cleaned_valid_df, cancelled_df, cleaning_summary)
    """
    df = raw_df.copy()

    core_cols = [
        "Invoice",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "Price",
        "Customer ID",
        "Country",
    ]

    original_rows = int(len(df))
    original_columns = int(df.shape[1])
    missing_values_raw = {col: int(df[col].isna().sum()) for col in core_cols if col in df.columns}
    missing_customer_ids_raw = int(df["Customer ID"].isna().sum())

    # 1. Remove exact duplicate rows across core transaction fields
    dedup_subset = [c for c in core_cols if c in df.columns]
    duplicate_mask = df.duplicated(subset=dedup_subset, keep="first")
    duplicate_rows_removed = int(duplicate_mask.sum())
    df = df.loc[~duplicate_mask].copy()
    rows_after_deduplication = int(len(df))

    # 2. Standardize string fields & parse numeric/datetime types
    df["Invoice"] = df["Invoice"].astype(str).str.strip()
    df["StockCode"] = df["StockCode"].astype(str).str.strip()
    df["Country"] = df["Country"].fillna("Unknown").astype(str).str.strip()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["Price"], errors="coerce")
    df["CustomerID"] = _format_customer_id(df["Customer ID"])

    # 3. Identify cancelled invoices (Invoice begins with 'C')
    is_cancelled = df["Invoice"].str.upper().str.startswith("C")
    cancelled_df = df.loc[is_cancelled].copy()
    cancelled_df["Revenue"] = cancelled_df["Quantity"] * cancelled_df["UnitPrice"]
    cancelled_df = _add_date_features(cancelled_df)
    cancelled_transactions = int(len(cancelled_df))
    cancelled_unique_invoices = int(cancelled_df["Invoice"].nunique())

    non_cancelled = df.loc[~is_cancelled].copy()

    # 4. Identify and exclude invalid non-cancelled transactions
    valid_mask = (
        non_cancelled["InvoiceDate"].notna()
        & non_cancelled["Quantity"].notna()
        & non_cancelled["UnitPrice"].notna()
        & (non_cancelled["Quantity"] > 0)
        & (non_cancelled["UnitPrice"] > 0)
    )
    invalid_transactions_removed = int((~valid_mask).sum())
    valid_df = non_cancelled.loc[valid_mask].copy()

    # 5. Handle missing product descriptions
    desc_missing = valid_df["Description"].isna() | (
        valid_df["Description"].astype(str).str.strip() == ""
    )
    missing_descriptions_filled = int(desc_missing.sum())
    valid_df["Description"] = (
        valid_df["Description"]
        .fillna("Unknown Product")
        .astype(str)
        .str.strip()
        .replace("", "Unknown Product")
    )

    # 6. Flag CustomerID availability (retain anonymous transactions for aggregate sales)
    valid_df["HasCustomerID"] = valid_df["CustomerID"].notna()
    missing_customer_ids_in_valid = int((~valid_df["HasCustomerID"]).sum())
    identified_customer_rows = int(valid_df["HasCustomerID"].sum())

    # 7. Calculate Revenue and extract date/time components
    valid_df["Revenue"] = valid_df["Quantity"] * valid_df["UnitPrice"]
    valid_df = _add_date_features(valid_df)

    # Select clean ordered columns
    output_cols = [
        "Invoice",
        "StockCode",
        "Description",
        "Quantity",
        "UnitPrice",
        "Revenue",
        "InvoiceDate",
        "Year",
        "Month",
        "MonthName",
        "YearMonth",
        "Day",
        "DayOfWeek",
        "DayOfWeekNum",
        "Hour",
        "CustomerID",
        "HasCustomerID",
        "Country",
    ]
    if "SourceSheet" in valid_df.columns:
        output_cols.append("SourceSheet")

    valid_df = valid_df[output_cols].reset_index(drop=True)

    cancelled_cols = [c for c in output_cols if c in cancelled_df.columns]
    cancelled_df = cancelled_df[cancelled_cols].reset_index(drop=True)

    summary = CleaningSummary(
        original_rows=original_rows,
        original_columns=original_columns,
        missing_values_raw=missing_values_raw,
        duplicate_rows_removed=duplicate_rows_removed,
        rows_after_deduplication=rows_after_deduplication,
        cancelled_transactions=cancelled_transactions,
        cancelled_unique_invoices=cancelled_unique_invoices,
        invalid_transactions_removed=invalid_transactions_removed,
        missing_descriptions_filled=missing_descriptions_filled,
        missing_customer_ids_raw=missing_customer_ids_raw,
        missing_customer_ids_in_valid=missing_customer_ids_in_valid,
        identified_customer_rows=identified_customer_rows,
        final_valid_transactions=int(len(valid_df)),
        final_valid_unique_invoices=int(valid_df["Invoice"].nunique()),
        final_unique_customers=int(valid_df.loc[valid_df["HasCustomerID"], "CustomerID"].nunique()),
        date_min=str(valid_df["InvoiceDate"].min()),
        date_max=str(valid_df["InvoiceDate"].max()),
    )

    if save_outputs:
        processed_dir.mkdir(parents=True, exist_ok=True)
        reports_dir.mkdir(parents=True, exist_ok=True)
        valid_df.to_csv(processed_dir / "cleaned_transactions.csv", index=False)
        cancelled_df.to_csv(processed_dir / "cancelled_transactions.csv", index=False)
        with open(reports_dir / "cleaning_summary.json", "w", encoding="utf-8") as f:
            json.dump(asdict(summary), f, indent=2)

    return valid_df, cancelled_df, summary


def _add_date_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extract Year, Month, MonthName, YearMonth, Day, DayOfWeek, and Hour."""
    dt = df["InvoiceDate"]
    df["Year"] = dt.dt.year
    df["Month"] = dt.dt.month
    df["MonthName"] = dt.dt.month_name()
    df["YearMonth"] = dt.dt.to_period("M").astype(str)
    df["Day"] = dt.dt.day
    df["DayOfWeek"] = dt.dt.day_name()
    df["DayOfWeekNum"] = dt.dt.dayofweek
    df["Hour"] = dt.dt.hour
    return df


def load_cleaned_data(
    processed_dir: Path = PROCESSED_DATA_DIR,
    reports_dir: Path = OUTPUT_REPORTS_DIR,
) -> tuple[Optional[pd.DataFrame], Optional[pd.DataFrame], Optional[CleaningSummary]]:
    """Load previously saved cleaned transactions, cancelled transactions, and summary."""
    cleaned_path = processed_dir / "cleaned_transactions.csv"
    cancelled_path = processed_dir / "cancelled_transactions.csv"
    summary_path = reports_dir / "cleaning_summary.json"

    if not cleaned_path.exists() or not summary_path.exists():
        return None, None, None

    cleaned_df = pd.read_csv(
        cleaned_path,
        dtype={"Invoice": str, "StockCode": str, "CustomerID": str},
        parse_dates=["InvoiceDate"],
        low_memory=False,
    )
    cancelled_df = (
        pd.read_csv(
            cancelled_path,
            dtype={"Invoice": str, "StockCode": str, "CustomerID": str},
            parse_dates=["InvoiceDate"],
            low_memory=False,
        )
        if cancelled_path.exists()
        else pd.DataFrame()
    )
    with open(summary_path, "r", encoding="utf-8") as f:
        summary_dict = json.load(f)
    summary = CleaningSummary(**summary_dict)
    return cleaned_df, cancelled_df, summary
