"""
End-to-end execution pipeline for Commerce360.

Runs:
1. Dataset loading (auto-downloads UCI Online Retail II if missing)
2. Data cleaning and validation summary
3. Exploratory Data Analysis (KPIs, monthly, product, customer, geo, timing)
4. RFM Customer Segmentation
5. SQLite database build and execution of all SQL queries
6. Static chart & report generation
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.customer_segmentation import compute_rfm_segmentation, export_rfm_chart
from src.data_cleaning import clean_retail_data
from src.data_loader import load_raw_dataset
from src.database import build_sqlite_database, execute_all_queries
from src.eda import (
    REPORTS_DIR,
    compute_cancellation_analysis,
    compute_customer_analysis,
    compute_geographical_analysis,
    compute_monthly_trends,
    compute_overall_kpis,
    compute_product_performance,
    compute_transaction_behaviour,
    compute_yearly_revenue,
    export_static_eda_charts,
    generate_business_insights,
)


def main() -> None:
    print("[1/6] Loading raw dataset...")
    raw_df, source_path = load_raw_dataset(auto_download=True)
    print(f"      Loaded {len(raw_df):,} rows x {raw_df.shape[1]} cols from {source_path}")

    print("[2/6] Running data cleaning pipeline...")
    cleaned_df, cancelled_df, summary = clean_retail_data(raw_df, save_outputs=True)
    print(f"      Original rows         : {summary.original_rows:,}")
    print(f"      Duplicates removed    : {summary.duplicate_rows_removed:,}")
    print(f"      Cancelled rows        : {summary.cancelled_transactions:,} ({summary.cancelled_unique_invoices:,} invoices)")
    print(f"      Invalid rows removed  : {summary.invalid_transactions_removed:,}")
    print(f"      Missing Customer IDs  : {summary.missing_customer_ids_in_valid:,} (retained for aggregate sales)")
    print(f"      Final valid rows      : {summary.final_valid_transactions:,} ({summary.final_valid_unique_invoices:,} invoices)")

    print("[3/6] Computing Exploratory Data Analysis...")
    kpis = compute_overall_kpis(cleaned_df)
    monthly_df = compute_monthly_trends(cleaned_df)
    yearly_df = compute_yearly_revenue(cleaned_df)
    prod_dict = compute_product_performance(cleaned_df, top_n=10)
    cust_dict = compute_customer_analysis(cleaned_df, top_n=10)
    geo_dict = compute_geographical_analysis(cleaned_df, top_n=10)
    behaviour_dict = compute_transaction_behaviour(cleaned_df)
    cancel_summary = compute_cancellation_analysis(cancelled_df, kpis["total_orders"])

    print(f"      Total Revenue         : £{kpis['total_revenue']:,.2f}")
    print(f"      Total Orders          : {kpis['total_orders']:,}")
    print(f"      Unique Customers      : {kpis['unique_customers']:,}")
    print(f"      Average Order Value   : £{kpis['average_order_value']:,.2f}")

    print("[4/6] Running RFM Customer Segmentation...")
    rfm_df, rfm_segments = compute_rfm_segmentation(cleaned_df)
    print("      RFM Segment Distribution:")
    for _, row in rfm_segments.iterrows():
        print(
            f"        - {row['Segment']:<20} | {int(row['Customers']):>5,} customers "
            f"({row['CustomerSharePct']:>5.1f}%) | £{row['TotalRevenue']:>12,.2f}"
        )

    print("[5/6] Building SQLite database & executing SQL queries...")
    db_path = build_sqlite_database(cleaned_df, cancelled_df, rfm_df)
    sql_results = execute_all_queries(db_path=db_path, save_report=True)
    print(f"      SQLite DB saved at    : {db_path}")
    print(f"      SQL queries executed  : {len(sql_results)}")

    print("[6/6] Exporting static charts, insights & JSON summary...")
    chart_paths = export_static_eda_charts(monthly_df, geo_dict, prod_dict, behaviour_dict)
    rfm_chart = export_rfm_chart(rfm_segments)
    if rfm_chart:
        chart_paths.append(rfm_chart)

    insights = generate_business_insights(
        kpis=kpis,
        monthly_df=monthly_df,
        geo_dict=geo_dict,
        cust_dict=cust_dict,
        prod_dict=prod_dict,
        cancel_summary=cancel_summary,
    )

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    full_report = {
        "cleaning_summary": asdict(summary),
        "kpis": kpis,
        "yearly_revenue": yearly_df.to_dict(orient="records"),
        "monthly_trends": monthly_df.to_dict(orient="records"),
        "top_10_products_revenue": prod_dict["top_by_revenue"].to_dict(orient="records"),
        "top_10_products_quantity": prod_dict["top_by_quantity"].to_dict(orient="records"),
        "customer_summary": cust_dict["summary"],
        "top_10_customers": cust_dict["top_customers"].to_dict(orient="records"),
        "top_10_countries": geo_dict["top_countries"].to_dict(orient="records"),
        "top_10_international": geo_dict["international_top"].to_dict(orient="records"),
        "cancellation_summary": {
            "cancelled_line_items": cancel_summary["cancelled_line_items"],
            "cancelled_invoices": cancel_summary["cancelled_invoices"],
            "cancellation_rate_pct": cancel_summary["cancellation_rate_pct"],
            "cancelled_value_abs": cancel_summary["cancelled_value_abs"],
        },
        "rfm_segments": rfm_segments.to_dict(orient="records"),
        "business_insights": insights,
    }
    with open(REPORTS_DIR / "eda_report.json", "w", encoding="utf-8") as f:
        json.dump(full_report, f, indent=2)

    print(f"      Saved {len(chart_paths)} charts and full JSON/Markdown reports.")
    print("Pipeline completed successfully.")


if __name__ == "__main__":
    main()
