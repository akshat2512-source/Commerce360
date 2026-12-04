"""
Customer Segmentation using RFM (Recency, Frequency, Monetary) Analysis.

Scoring methodology:
- Only identified customers (HasCustomerID == True) are included.
- Reference date = max(InvoiceDate) + 1 day.
- Recency (R): Days since last purchase (lower is better -> score 5 is most recent).
- Frequency (F): Count of unique valid invoices (higher is better -> score 5 is highest).
- Monetary (M): Total Revenue spent (higher is better -> score 5 is highest).
- Scores 1-5 are assigned via rank-based quintiles to handle ties cleanly.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

CHARTS_DIR = Path(__file__).resolve().parent.parent / "outputs" / "charts"


def _assign_quintile_score(series: pd.Series, ascending_best: bool) -> pd.Series:
    """Assign integer scores 1..5 using rank-based quintiles (handles small subsets safely)."""
    n = len(series)
    if n == 0:
        return pd.Series(dtype=int)
    if n < 5:
        # Fallback for very small filtered selections
        ranks = series.rank(method="average", ascending=not ascending_best)
        scaled = ((ranks - 1) / max(n - 1, 1) * 4 + 1).round().astype(int)
        return scaled.clip(1, 5)

    ranked = series.rank(method="first", ascending=True)
    labels = [5, 4, 3, 2, 1] if ascending_best else [1, 2, 3, 4, 5]
    return pd.qcut(ranked, q=5, labels=labels).astype(int)


def assign_rfm_segment(row: pd.Series) -> str:
    """Map R, F, M scores (1-5) deterministically to business-meaningful segments."""
    r, f, m = int(row["R_Score"]), int(row["F_Score"]), int(row["M_Score"])

    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 4:
        return "Loyal Customers"
    if r >= 4 and f in (2, 3):
        return "Potential Loyalists"
    if r >= 4 and f == 1:
        return "New Customers"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r <= 2 and f <= 2:
        return "Hibernating"
    return "Needs Attention"


def compute_rfm_segmentation(
    df: pd.DataFrame, reference_date: Optional[pd.Timestamp] = None
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Compute customer-level RFM metrics, scores, and segment summary.

    Returns:
        (rfm_customers_df, segment_summary_df)
    """
    cust_df = df.loc[df["HasCustomerID"] == True] if "HasCustomerID" in df.columns else df.dropna(subset=["CustomerID"])

    if cust_df.empty:
        empty_rfm = pd.DataFrame(
            columns=[
                "CustomerID", "Country", "Recency", "Frequency", "Monetary",
                "R_Score", "F_Score", "M_Score", "RFM_Score", "RFM_Total", "Segment",
            ]
        )
        empty_seg = pd.DataFrame(
            columns=[
                "Segment", "Customers", "CustomerSharePct",
                "AvgRecency", "AvgFrequency", "AvgMonetary",
                "TotalRevenue", "RevenueSharePct",
            ]
        )
        return empty_rfm, empty_seg

    ref_date = reference_date if reference_date is not None else cust_df["InvoiceDate"].max() + pd.Timedelta(days=1)

    rfm = (
        cust_df.groupby("CustomerID", as_index=False)
        .agg(
            Country=("Country", lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0]),
            LastPurchase=("InvoiceDate", "max"),
            Frequency=("Invoice", "nunique"),
            Monetary=("Revenue", "sum"),
        )
    )
    rfm["Recency"] = (ref_date - rfm["LastPurchase"]).dt.days.clip(lower=1)
    rfm["Monetary"] = rfm["Monetary"].round(2)

    rfm["R_Score"] = _assign_quintile_score(rfm["Recency"], ascending_best=True)
    rfm["F_Score"] = _assign_quintile_score(rfm["Frequency"], ascending_best=False)
    rfm["M_Score"] = _assign_quintile_score(rfm["Monetary"], ascending_best=False)

    rfm["RFM_Score"] = (
        rfm["R_Score"].astype(str) + rfm["F_Score"].astype(str) + rfm["M_Score"].astype(str)
    )
    rfm["RFM_Total"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]
    rfm["Segment"] = rfm.apply(assign_rfm_segment, axis=1)

    rfm = rfm.drop(columns=["LastPurchase"]).sort_values(["Monetary", "Frequency"], ascending=False).reset_index(drop=True)

    total_customers = len(rfm)
    total_revenue = rfm["Monetary"].sum()

    segment_summary = (
        rfm.groupby("Segment", as_index=False)
        .agg(
            Customers=("CustomerID", "count"),
            AvgRecency=("Recency", "mean"),
            AvgFrequency=("Frequency", "mean"),
            AvgMonetary=("Monetary", "mean"),
            TotalRevenue=("Monetary", "sum"),
        )
        .sort_values("TotalRevenue", ascending=False)
        .reset_index(drop=True)
    )
    segment_summary["CustomerSharePct"] = (segment_summary["Customers"] / total_customers * 100.0).round(2)
    segment_summary["RevenueSharePct"] = (
        (segment_summary["TotalRevenue"] / total_revenue * 100.0).round(2) if total_revenue > 0 else 0.0
    )
    segment_summary["AvgRecency"] = segment_summary["AvgRecency"].round(1)
    segment_summary["AvgFrequency"] = segment_summary["AvgFrequency"].round(2)
    segment_summary["AvgMonetary"] = segment_summary["AvgMonetary"].round(2)
    segment_summary["TotalRevenue"] = segment_summary["TotalRevenue"].round(2)

    cols = [
        "Segment", "Customers", "CustomerSharePct",
        "AvgRecency", "AvgFrequency", "AvgMonetary",
        "TotalRevenue", "RevenueSharePct",
    ]
    return rfm, segment_summary[cols]


def export_rfm_chart(segment_summary: pd.DataFrame, charts_dir: Path = CHARTS_DIR) -> Optional[Path]:
    """Export a clean static PNG chart of RFM segment customer counts and revenue."""
    if segment_summary.empty:
        return None
    charts_dir.mkdir(parents=True, exist_ok=True)
    plot_df = segment_summary.sort_values("Customers", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    ax1.barh(plot_df["Segment"], plot_df["Customers"], color="#1B365D")
    ax1.set_title("Customers by RFM Segment", fontsize=12, fontweight="bold", color="#1B365D")
    ax1.set_xlabel("Number of Customers")
    ax1.grid(axis="x", linestyle="--", alpha=0.4)

    plot_rev = segment_summary.sort_values("TotalRevenue", ascending=True)
    ax2.barh(plot_rev["Segment"], plot_rev["TotalRevenue"], color="#2E86AB")
    ax2.set_title("Total Revenue (£) by RFM Segment", fontsize=12, fontweight="bold", color="#1B365D")
    ax2.set_xlabel("Revenue (£)")
    ax2.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout()
    out_path = charts_dir / "rfm_segments.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path
