"""
Data loading utilities for Commerce360.

Downloads the Online Retail II dataset from the UCI Machine Learning Repository
(https://archive.ics.uci.edu/dataset/502/online+retail+ii) if not already present,
and supports loading CSV and Excel files (including multi-sheet workbooks).
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Optional

import pandas as pd
import requests

UCI_DATASET_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
UCI_DATASET_PAGE = "https://archive.ics.uci.edu/dataset/502/online+retail+ii"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"

COLUMN_ALIASES = {
    "invoiceno": "Invoice",
    "invoice": "Invoice",
    "invoice_no": "Invoice",
    "stockcode": "StockCode",
    "stock_code": "StockCode",
    "description": "Description",
    "quantity": "Quantity",
    "invoicedate": "InvoiceDate",
    "invoice_date": "InvoiceDate",
    "unitprice": "Price",
    "unit_price": "Price",
    "price": "Price",
    "customerid": "Customer ID",
    "customer_id": "Customer ID",
    "customer id": "Customer ID",
    "country": "Country",
}

EXPECTED_COLUMNS = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]


def standardize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize column names to match Online Retail II schema."""
    rename_map = {}
    for col in df.columns:
        normalized = str(col).strip().lower()
        if normalized in COLUMN_ALIASES:
            rename_map[col] = COLUMN_ALIASES[normalized]
    df = df.rename(columns=rename_map)

    missing = [col for col in EXPECTED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(
            f"Dataset is missing required columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )
    return df[EXPECTED_COLUMNS].copy()


def download_uci_dataset(raw_dir: Path = RAW_DATA_DIR, timeout: int = 300) -> Path:
    """Download and extract the Online Retail II dataset from UCI into raw_dir."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    zip_path = raw_dir / "online_retail_ii.zip"

    headers = {"User-Agent": "Mozilla/5.0 (Commerce360 Analytics Client)"}
    response = requests.get(UCI_DATASET_URL, headers=headers, stream=True, timeout=(15, timeout))
    response.raise_for_status()

    with open(zip_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)

    extracted_files: list[Path] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.namelist():
            if member.lower().endswith((".xlsx", ".xls", ".csv")):
                target_path = raw_dir / Path(member).name
                with zf.open(member) as src, open(target_path, "wb") as dst:
                    dst.write(src.read())
                extracted_files.append(target_path)

    if not extracted_files:
        raise FileNotFoundError(
            "Downloaded UCI archive did not contain an Excel or CSV dataset file."
        )

    return extracted_files[0]


def find_raw_data_file(raw_dir: Path = RAW_DATA_DIR) -> Optional[Path]:
    """Locate an existing raw CSV or Excel file in raw_dir."""
    if not raw_dir.exists():
        return None
    for ext in ("*.csv", "*.xlsx", "*.xls"):
        matches = sorted(raw_dir.glob(ext))
        if matches:
            return matches[0]
    return None


def load_excel_all_sheets(source: Path | io.BytesIO) -> pd.DataFrame:
    """Load all sheets from an Excel workbook and concatenate them."""
    excel_file = pd.ExcelFile(source, engine="openpyxl")
    frames = []
    for sheet in excel_file.sheet_names:
        sheet_df = pd.read_excel(excel_file, sheet_name=sheet)
        sheet_df = standardize_columns(sheet_df)
        sheet_df["SourceSheet"] = sheet
        frames.append(sheet_df)
    return pd.concat(frames, ignore_index=True)


def load_uploaded_file(uploaded_file) -> pd.DataFrame:
    """Load a CSV or Excel file uploaded via Streamlit file_uploader."""
    filename = uploaded_file.name.lower()
    raw_bytes = uploaded_file.getvalue()
    buffer = io.BytesIO(raw_bytes)

    if filename.endswith(".csv"):
        df = pd.read_csv(buffer, encoding="utf-8", low_memory=False)
        df = standardize_columns(df)
        df["SourceSheet"] = "Uploaded CSV"
        return df
    if filename.endswith((".xlsx", ".xls")):
        return load_excel_all_sheets(buffer)
    raise ValueError("Unsupported file format. Please upload a .csv or .xlsx file.")


def load_raw_dataset(
    file_path: Optional[Path | str] = None,
    auto_download: bool = True,
    cache_csv: bool = True,
) -> tuple[pd.DataFrame, Path]:
    """
    Load the Online Retail II dataset from disk or download it from UCI.

    Returns:
        Tuple of (raw DataFrame, Path to source file).
    """
    RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
    cached_raw_csv = RAW_DATA_DIR / "online_retail_ii_raw.csv"

    if file_path is not None:
        target = Path(file_path)
    else:
        # Prefer fast cached CSV if already extracted from Excel
        if cached_raw_csv.exists():
            df = pd.read_csv(cached_raw_csv, low_memory=False)
            return df, cached_raw_csv
        target = find_raw_data_file(RAW_DATA_DIR)
        if target is None and auto_download:
            target = download_uci_dataset(RAW_DATA_DIR)

    if target is None or not target.exists():
        raise FileNotFoundError(
            f"No dataset found in {RAW_DATA_DIR}. Place a CSV/Excel file there or enable auto_download."
        )

    suffix = target.suffix.lower()
    if suffix == ".csv":
        df = pd.read_csv(target, encoding_errors="replace", low_memory=False)
        if "SourceSheet" in df.columns:
            source_sheet = df["SourceSheet"]
            df = standardize_columns(df)
            df["SourceSheet"] = source_sheet
        else:
            df = standardize_columns(df)
            df["SourceSheet"] = target.name
    elif suffix in (".xlsx", ".xls"):
        df = load_excel_all_sheets(target)
        if cache_csv and not cached_raw_csv.exists():
            df.to_csv(cached_raw_csv, index=False)
    else:
        raise ValueError(f"Unsupported file extension: {suffix}")

    return df, target
