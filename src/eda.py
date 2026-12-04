"""
Exploratory Data Analysis (EDA) module for Commerce360.

All metrics are computed dynamically from cleaned DataFrames so that
CLI reports, SQL outputs, and the Streamlit dashboard remain consistent.
Handles empty filtered subsets gracefully.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

CHARTS_DIR = Path(__file__).resolve().parent.parent / "outputs" / "charts"
REPORTS_DIR = Path(__file__).resolve().parent.parent / "outputs" / "reports"


def compute_overall_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute core executive KPIs from valid transactions."""
    if df.empty:
        return {
            "total_revenue": 0.0,
            "total_orders": 0,
            "total_units_sold": 0,
            "unique_customers": 0,
            "unique_products": 0,
            "average_order_value": 0.0,
            "avg_revenue_per_customer": 0.0,
            "avg_basket_size": 0.0,
            "identified_revenue": 0.0,
            "anonymous_revenue_pct": 0.0,
        }

    total_revenue = float(df["Revenue"].sum())
    total_orders = int(df["Invoice"].nunique())
    total_units = int(df["Quantity"].sum())
    unique_products = int(df["StockCode"].nunique())

    cust_df = df.loc[df["HasCustomerID"] == True] if "HasCustomerID" in df.columns else df.dropna(subset=["CustomerID"])
    unique_customers = int(cust_df["CustomerID"].nunique())
    identified_revenue = float(cust_df["Revenue"].sum())

    aov = total_revenue / total_orders if total_orders > 0 else 0.0
    avg_rev_per_customer = identified_revenue / unique_customers if unique_customers > 0 else 0.0
    avg_basket_size = total_units / total_orders if total_orders > 0 else 0.0
    anon_pct = ((total_revenue - identified_revenue) / total_revenue * 100.0) if total_revenue > 0 else 0.0

    return {
        "total_revenue": round(total_revenue, 2),
        "total_orders": total_orders,
        "total_units_sold": total_units,
        "unique_customers": unique_customers,
        "unique_products": unique_products,
        "average_order_value": round(aov, 2),
        "avg_revenue_per_customer": round(avg_rev_per_customer, 2),
        "avg_basket_size": round(avg_basket_size, 2),
        "identified_revenue": round(identified_revenue, 2),
        "anonymous_revenue_pct": round(anon_pct, 2),
    }


def compute_monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
    """Compute monthly revenue, order count, units sold, active days, and MoM growth."""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "YearMonth", "Year", "Month", "MonthName",
                "Revenue", "Orders", "UnitsSold", "ActiveDays",
                "IsIncompleteMonth", "MoMGrowthPct",
            ]
        )

    monthly = (
        df.groupby(["YearMonth", "Year", "Month", "MonthName"], as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("Invoice", "nunique"),
            UnitsSold=("Quantity", "sum"),
            ActiveDays=("InvoiceDate", lambda s: s.dt.date.nunique()),
            MaxDay=("Day", "max"),
        )
        .sort_values(["Year", "Month"])
        .reset_index(drop=True)
    )
    monthly["IsIncompleteMonth"] = monthly["ActiveDays"] < 15
    monthly["MoMGrowthPct"] = monthly["Revenue"].pct_change() * 100.0
    monthly["Revenue"] = monthly["Revenue"].round(2)
    monthly["MoMGrowthPct"] = monthly["MoMGrowthPct"].round(2)
    return monthly


def compute_yearly_revenue(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate revenue, orders, and units sold by calendar year."""
    if df.empty:
        return pd.DataFrame(columns=["Year", "Revenue", "Orders", "UnitsSold"])
    return (
        df.groupby("Year", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("Invoice", "nunique"),
            UnitsSold=("Quantity", "sum"),
        )
        .sort_values("Year")
        .reset_index(drop=True)
    )


def compute_product_performance(df: pd.DataFrame, top_n: int = 10) -> dict[str, pd.DataFrame]:
    """Compute product-level metrics by revenue, quantity, and contribution share."""
    if df.empty:
        empty = pd.DataFrame(
            columns=["StockCode", "Description", "Revenue", "UnitsSold", "Orders", "AvgUnitPrice", "RevenueSharePct"]
        )
        return {"all_products": empty, "top_by_revenue": empty, "top_by_quantity": empty, "high_vol_low_rev": empty}

    # Map each StockCode to its most frequent Description for consistent grouping
    desc_map = (
        df.groupby("StockCode")["Description"]
        .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0])
    )

    prod = (
        df.groupby("StockCode", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            UnitsSold=("Quantity", "sum"),
            Orders=("Invoice", "nunique"),
            AvgUnitPrice=("UnitPrice", "mean"),
        )
    )
    prod["Description"] = prod["StockCode"].map(desc_map)
    total_rev = prod["Revenue"].sum()
    prod["RevenueSharePct"] = np.where(total_rev > 0, prod["Revenue"] / total_rev * 100.0, 0.0)
    prod["Revenue"] = prod["Revenue"].round(2)
    prod["AvgUnitPrice"] = prod["AvgUnitPrice"].round(2)
    prod["RevenueSharePct"] = prod["RevenueSharePct"].round(2)

    cols = ["StockCode", "Description", "Revenue", "UnitsSold", "Orders", "AvgUnitPrice", "RevenueSharePct"]
    prod = prod[cols]

    top_rev = prod.sort_values("Revenue", ascending=False).head(top_n).reset_index(drop=True)
    top_qty = prod.sort_values("UnitsSold", ascending=False).head(top_n).reset_index(drop=True)

    # High sales volume (>= 90th percentile units) but lower unit price / revenue efficiency
    qty_thresh = prod["UnitsSold"].quantile(0.90) if len(prod) >= 10 else prod["UnitsSold"].median()
    high_vol_low_rev = (
        prod.loc[prod["UnitsSold"] >= qty_thresh]
        .sort_values(["AvgUnitPrice", "UnitsSold"], ascending=[True, False])
        .head(top_n)
        .reset_index(drop=True)
    )

    return {
        "all_products": prod.sort_values("Revenue", ascending=False).reset_index(drop=True),
        "top_by_revenue": top_rev,
        "top_by_quantity": top_qty,
        "high_vol_low_rev": high_vol_low_rev,
    }


def compute_customer_analysis(df: pd.DataFrame, top_n: int = 10) -> dict[str, Any]:
    """Compute customer-level KPIs, repeat vs one-time breakdown, and top customers."""
    cust_df = df.loc[df["HasCustomerID"] == True] if "HasCustomerID" in df.columns else df.dropna(subset=["CustomerID"])

    if cust_df.empty:
        empty_cust = pd.DataFrame(columns=["CustomerID", "Country", "Orders", "UnitsSold", "TotalRevenue", "AvgOrderValue"])
        return {
            "summary": {
                "unique_customers": 0,
                "repeat_customers": 0,
                "one_time_customers": 0,
                "repeat_rate_pct": 0.0,
                "avg_revenue_per_customer": 0.0,
                "avg_orders_per_customer": 0.0,
            },
            "customer_table": empty_cust,
            "top_customers": empty_cust,
        }

    cust_table = (
        cust_df.groupby("CustomerID", as_index=False)
        .agg(
            Country=("Country", lambda s: s.mode().iloc[0] if not s.mode().empty else s.iloc[0]),
            Orders=("Invoice", "nunique"),
            UnitsSold=("Quantity", "sum"),
            TotalRevenue=("Revenue", "sum"),
        )
    )
    cust_table["AvgOrderValue"] = (cust_table["TotalRevenue"] / cust_table["Orders"]).round(2)
    cust_table["TotalRevenue"] = cust_table["TotalRevenue"].round(2)
    cust_table["CustomerType"] = np.where(cust_table["Orders"] > 1, "Repeat", "One-Time")
    cust_table = cust_table.sort_values("TotalRevenue", ascending=False).reset_index(drop=True)

    unique_customers = int(len(cust_table))
    repeat_customers = int((cust_table["Orders"] > 1).sum())
    one_time_customers = unique_customers - repeat_customers
    repeat_rate = (repeat_customers / unique_customers * 100.0) if unique_customers > 0 else 0.0

    summary = {
        "unique_customers": unique_customers,
        "repeat_customers": repeat_customers,
        "one_time_customers": one_time_customers,
        "repeat_rate_pct": round(repeat_rate, 2),
        "avg_revenue_per_customer": round(float(cust_table["TotalRevenue"].mean()), 2),
        "avg_orders_per_customer": round(float(cust_table["Orders"].mean()), 2),
    }

    return {
        "summary": summary,
        "customer_table": cust_table,
        "top_customers": cust_table.head(top_n).reset_index(drop=True),
    }


def compute_geographical_analysis(df: pd.DataFrame, top_n: int = 10) -> dict[str, pd.DataFrame]:
    """Compute country-level revenue, orders, AOV, and non-UK international comparison."""
    if df.empty:
        empty = pd.DataFrame(columns=["Country", "Revenue", "Orders", "UnitsSold", "Customers", "AOV", "RevenueSharePct"])
        return {"all_countries": empty, "top_countries": empty, "international_top": empty}

    country_df = (
        df.groupby("Country", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("Invoice", "nunique"),
            UnitsSold=("Quantity", "sum"),
            Customers=("CustomerID", "nunique"),
        )
        .sort_values("Revenue", ascending=False)
        .reset_index(drop=True)
    )
    total_rev = country_df["Revenue"].sum()
    country_df["AOV"] = np.where(country_df["Orders"] > 0, country_df["Revenue"] / country_df["Orders"], 0.0).round(2)
    country_df["RevenueSharePct"] = np.where(total_rev > 0, country_df["Revenue"] / total_rev * 100.0, 0.0).round(2)
    country_df["Revenue"] = country_df["Revenue"].round(2)

    intl_df = country_df.loc[country_df["Country"] != "United Kingdom"].head(top_n).reset_index(drop=True)

    return {
        "all_countries": country_df,
        "top_countries": country_df.head(top_n).reset_index(drop=True),
        "international_top": intl_df,
    }


def compute_transaction_behaviour(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Analyze day-of-week, hourly patterns, and order-level value/quantity distributions."""
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    if df.empty:
        return {
            "by_day": pd.DataFrame(columns=["DayOfWeek", "Orders", "Revenue", "UnitsSold"]),
            "by_hour": pd.DataFrame(columns=["Hour", "Orders", "Revenue", "UnitsSold"]),
            "invoice_totals": pd.DataFrame(columns=["Invoice", "OrderValue", "OrderUnits"]),
        }

    by_day = (
        df.groupby("DayOfWeek", as_index=False)
        .agg(Orders=("Invoice", "nunique"), Revenue=("Revenue", "sum"), UnitsSold=("Quantity", "sum"))
    )
    by_day["DayOfWeek"] = pd.Categorical(by_day["DayOfWeek"], categories=day_order, ordered=True)
    by_day = by_day.sort_values("DayOfWeek").reset_index(drop=True)
    by_day["DayOfWeek"] = by_day["DayOfWeek"].astype(str)
    by_day["Revenue"] = by_day["Revenue"].round(2)

    by_hour = (
        df.groupby("Hour", as_index=False)
        .agg(Orders=("Invoice", "nunique"), Revenue=("Revenue", "sum"), UnitsSold=("Quantity", "sum"))
        .sort_values("Hour")
        .reset_index(drop=True)
    )
    by_hour["Revenue"] = by_hour["Revenue"].round(2)

    invoice_totals = (
        df.groupby("Invoice", as_index=False)
        .agg(OrderValue=("Revenue", "sum"), OrderUnits=("Quantity", "sum"))
    )
    invoice_totals["OrderValue"] = invoice_totals["OrderValue"].round(2)

    return {
        "by_day": by_day,
        "by_hour": by_hour,
        "invoice_totals": invoice_totals,
    }


def compute_cancellation_analysis(
    cancelled_df: pd.DataFrame, valid_orders_count: int
) -> dict[str, Any]:
    """Summarize cancelled order patterns separately from valid sales."""
    if cancelled_df is None or cancelled_df.empty:
        return {
            "cancelled_line_items": 0,
            "cancelled_invoices": 0,
            "cancellation_rate_pct": 0.0,
            "cancelled_value_abs": 0.0,
            "top_cancelled_countries": pd.DataFrame(columns=["Country", "CancelledInvoices", "CancelledValue"]),
        }

    cancelled_invoices = int(cancelled_df["Invoice"].nunique())
    total_attempted = valid_orders_count + cancelled_invoices
    cancel_rate = (cancelled_invoices / total_attempted * 100.0) if total_attempted > 0 else 0.0
    cancelled_value_abs = float(cancelled_df["Revenue"].abs().sum())

    top_countries = (
        cancelled_df.groupby("Country", as_index=False)
        .agg(
            CancelledInvoices=("Invoice", "nunique"),
            CancelledValue=("Revenue", lambda s: round(float(s.abs().sum()), 2)),
        )
        .sort_values("CancelledInvoices", ascending=False)
        .head(10)
        .reset_index(drop=True)
    )

    return {
        "cancelled_line_items": int(len(cancelled_df)),
        "cancelled_invoices": cancelled_invoices,
        "cancellation_rate_pct": round(cancel_rate, 2),
        "cancelled_value_abs": round(cancelled_value_abs, 2),
        "top_cancelled_countries": top_countries,
    }


def generate_business_insights(
    kpis: dict[str, Any],
    monthly_df: pd.DataFrame,
    geo_dict: dict[str, pd.DataFrame],
    cust_dict: dict[str, Any],
    prod_dict: dict[str, pd.DataFrame],
    cancel_summary: dict[str, Any],
) -> list[dict[str, str]]:
    """Generate evidence-based business insights directly from calculated metrics."""
    insights: list[dict[str, str]] = []

    # 1. Seasonal / Monthly Peak Revenue
    complete_months = monthly_df.loc[~monthly_df["IsIncompleteMonth"]] if not monthly_df.empty else monthly_df
    if not complete_months.empty:
        peak_row = complete_months.loc[complete_months["Revenue"].idxmax()]
        low_row = complete_months.loc[complete_months["Revenue"].idxmin()]
        insights.append({
            "title": "Strong Q4 Seasonal Revenue Concentration",
            "finding": (
                f"Among complete calendar months, {peak_row['YearMonth']} ({peak_row['MonthName']} {int(peak_row['Year'])}) "
                f"achieved the highest revenue at £{peak_row['Revenue']:,.2f} across {int(peak_row['Orders']):,} orders, "
                f"compared to the lowest full month {low_row['YearMonth']} at £{low_row['Revenue']:,.2f}."
            ),
            "why_it_matters": "Peak demand builds sharply ahead of the year-end holiday season, creating inventory and fulfilment bottlenecks if capacity is flat year-round.",
            "action": "Scale warehouse staffing, stock top-moving SKUs 6–8 weeks before October, and run off-peak bundle promotions during slower Q1/Q2 months.",
        })

    # 2. Geographic Concentration (UK vs International)
    all_countries = geo_dict.get("all_countries", pd.DataFrame())
    if not all_countries.empty:
        top_country = all_countries.iloc[0]
        intl = geo_dict.get("international_top", pd.DataFrame())
        intl_text = ""
        if not intl.empty:
            top_intl = intl.iloc[0]
            intl_text = f" Outside {top_country['Country']}, {top_intl['Country']} leads international markets with £{top_intl['Revenue']:,.2f} ({top_intl['RevenueSharePct']:.2f}% share, AOV £{top_intl['AOV']:,.2f})."
        insights.append({
            "title": "Heavy Domestic Market Concentration with High-AOV Export Pockets",
            "finding": (
                f"{top_country['Country']} generates £{top_country['Revenue']:,.2f} "
                f"({top_country['RevenueSharePct']:.2f}% of total revenue across {int(top_country['Orders']):,} orders).{intl_text}"
            ),
            "why_it_matters": "Over-reliance on a single domestic market exposes revenue to local economic shifts, while top export markets show strong order values.",
            "action": "Expand localized shipping tiers and wholesale partnerships in the top 3–5 international markets (EIRE, Netherlands, Germany, France) to diversify revenue.",
        })

    # 3. Customer Retention & Repeat Purchasing
    csum = cust_dict.get("summary", {})
    if csum.get("unique_customers", 0) > 0:
        insights.append({
            "title": "High Repeat Purchase Rate Among Identified Customers",
            "finding": (
                f"Of {csum['unique_customers']:,} identified customers, {csum['repeat_customers']:,} "
                f"({csum['repeat_rate_pct']:.2f}%) placed more than one order, averaging {csum['avg_orders_per_customer']:.2f} orders "
                f"and £{csum['avg_revenue_per_customer']:,.2f} in lifetime spend per customer."
            ),
            "why_it_matters": "Retaining repeat buyers is significantly more cost-effective than acquiring new customers and drives predictable recurring wholesale/retail revenue.",
            "action": "Launch a loyalty tier for repeat buyers and trigger automated 30-day win-back emails for one-time buyers before they churn.",
        })

    # 4. Product Revenue Concentration (Pareto)
    all_prod = prod_dict.get("all_products", pd.DataFrame())
    if not all_prod.empty:
        top10_share = float(all_prod.head(10)["RevenueSharePct"].sum())
        non_merch = {"M", "DOT", "POST", "BANK CHARGES", "ADJUST", "ADJUST2", "C2", "CRUK"}
        merch_prod = all_prod.loc[~all_prod["StockCode"].isin(non_merch)]
        top_merch = merch_prod.iloc[0] if not merch_prod.empty else all_prod.iloc[0]
        insights.append({
            "title": "Revenue Skew Toward Core Hero Merchandise & Operational Charges",
            "finding": (
                f"The top 10 StockCodes out of {kpis['unique_products']:,} account for {top10_share:.2f}% of total revenue. "
                f"Excluding operational/postage codes (M, DOT, POST), the #1 physical merchandise SKU is "
                f"{top_merch['StockCode']} ({top_merch['Description']}) with £{top_merch['Revenue']:,.2f} across {int(top_merch['UnitsSold']):,} units."
            ),
            "why_it_matters": "Stockouts or pricing errors on top hero products immediately impact overall gross revenue, while separating postage/manual fees prevents distorted merchandise rankings.",
            "action": "Maintain safety stock alerts for top 20 merchandise SKUs, tag non-merchandise fee codes separately in BI reports, and cross-sell accessories alongside hero items.",
        })

    # 5. Order Cancellations & Revenue Leakage
    if cancel_summary.get("cancelled_invoices", 0) > 0:
        insights.append({
            "title": "Measurable Revenue Leakage from Order Cancellations",
            "finding": (
                f"{cancel_summary['cancelled_invoices']:,} cancelled invoices were recorded ({cancel_summary['cancellation_rate_pct']:.2f}% of all attempted orders), "
                f"representing £{cancel_summary['cancelled_value_abs']:,.2f} in gross cancelled order value."
            ),
            "why_it_matters": "Cancellations distort uncleaned sales reporting and create reverse-logistics, restocking, and customer satisfaction costs.",
            "action": "Audit the highest-cancellation SKUs and bulk B2B orders to add pre-dispatch order confirmation and stricter stock-availability checks.",
        })

    # 6. Anonymous Checkout Revenue
    if kpis.get("anonymous_revenue_pct", 0) > 0:
        insights.append({
            "title": "Guest / Unidentified Transactions Limit Full Customer Tracking",
            "finding": (
                f"{kpis['anonymous_revenue_pct']:.2f}% of total valid revenue (£{kpis['total_revenue'] - kpis['identified_revenue']:,.2f}) "
                f"comes from transactions without a recorded Customer ID."
            ),
            "why_it_matters": "Missing customer identifiers prevent attributing those purchases to retention cohorts, LTV, or RFM segments.",
            "action": "Incentivize account creation or email capture at checkout with first-order perks to reduce unattributed transactions.",
        })

    return insights


def export_static_eda_charts(
    monthly_df: pd.DataFrame,
    geo_dict: dict[str, pd.DataFrame],
    prod_dict: dict[str, pd.DataFrame],
    behaviour_dict: dict[str, pd.DataFrame],
    charts_dir: Path = CHARTS_DIR,
) -> list[Path]:
    """Save clean static PNG charts for documentation and reporting."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    navy = "#1B365D"
    teal = "#2E86AB"

    plt.rcParams.update({"axes.edgecolor": "#CCCCCC", "axes.linewidth": 0.8})

    # 1. Monthly Revenue Trend
    if not monthly_df.empty:
        fig, ax = plt.subplots(figsize=(11, 4.5))
        ax.plot(monthly_df["YearMonth"], monthly_df["Revenue"], marker="o", color=navy, linewidth=2.2)
        ax.fill_between(monthly_df["YearMonth"], monthly_df["Revenue"], alpha=0.12, color=teal)
        ax.set_title("Monthly Revenue Trend (£)", fontsize=13, fontweight="bold", color=navy, pad=10)
        ax.set_ylabel("Revenue (£)")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        plt.tight_layout()
        p = charts_dir / "monthly_revenue_trend.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved_paths.append(p)

    # 2. Top 10 Products by Revenue
    top_prod = prod_dict.get("top_by_revenue", pd.DataFrame())
    if not top_prod.empty:
        fig, ax = plt.subplots(figsize=(10, 5))
        plot_df = top_prod.iloc[::-1]
        labels = [f"{d[:32]}..." if len(d) > 32 else d for d in plot_df["Description"]]
        ax.barh(labels, plot_df["Revenue"], color=navy)
        ax.set_title("Top 10 Products by Revenue (£)", fontsize=13, fontweight="bold", color=navy, pad=10)
        ax.set_xlabel("Revenue (£)")
        ax.grid(axis="x", linestyle="--", alpha=0.4)
        plt.tight_layout()
        p = charts_dir / "top_10_products_revenue.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved_paths.append(p)

    # 3. Top 10 International Countries (excl. UK)
    intl = geo_dict.get("international_top", pd.DataFrame())
    if not intl.empty:
        fig, ax = plt.subplots(figsize=(10, 4.8))
        plot_df = intl.iloc[::-1]
        ax.barh(plot_df["Country"], plot_df["Revenue"], color=teal)
        ax.set_title("Top 10 International Markets by Revenue (Excl. UK)", fontsize=13, fontweight="bold", color=navy, pad=10)
        ax.set_xlabel("Revenue (£)")
        ax.grid(axis="x", linestyle="--", alpha=0.4)
        plt.tight_layout()
        p = charts_dir / "top_10_international_countries.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved_paths.append(p)

    # 4. Orders by Day of Week & Hour
    by_day = behaviour_dict.get("by_day", pd.DataFrame())
    by_hour = behaviour_dict.get("by_hour", pd.DataFrame())
    if not by_day.empty and not by_hour.empty:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))
        ax1.bar(by_day["DayOfWeek"], by_day["Orders"], color=navy)
        ax1.set_title("Orders by Day of Week", fontsize=12, fontweight="bold", color=navy)
        ax1.tick_params(axis="x", rotation=30)
        ax1.grid(axis="y", linestyle="--", alpha=0.4)

        ax2.bar(by_hour["Hour"].astype(str), by_hour["Orders"], color=teal)
        ax2.set_title("Orders by Hour of Day", fontsize=12, fontweight="bold", color=navy)
        ax2.set_xlabel("Hour (24h)")
        ax2.grid(axis="y", linestyle="--", alpha=0.4)

        plt.tight_layout()
        p = charts_dir / "order_timing_patterns.png"
        fig.savefig(p, dpi=150)
        plt.close(fig)
        saved_paths.append(p)

    return saved_paths
