"""
Commerce360 | Business Intelligence & Analytics
Interactive Streamlit Dashboard for E-Commerce Sales, Customer Behaviour & RFM Intelligence.


# Run end-to-end cleaning, EDA, RFM, SQLite DB build & SQL execution
python run_pipeline.py

# Run unit & integration checks
python -c "from tests.test_pipeline import *; test_cleaning_and_kpis(); test_empty_filter_safety(); test_sqlite_and_queries(); print('ALL UNIT TESTS PASSED')"

# Launch the Streamlit dashboard
python -m streamlit run dashboard/app.py

"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.customer_segmentation import compute_rfm_segmentation
from src.data_cleaning import CleaningSummary, clean_retail_data, load_cleaned_data
from src.data_loader import UCI_DATASET_PAGE, load_raw_dataset, load_uploaded_file
from src.database import DB_PATH, build_sqlite_database, execute_all_queries
from src.eda import (
    compute_cancellation_analysis,
    compute_customer_analysis,
    compute_geographical_analysis,
    compute_monthly_trends,
    compute_overall_kpis,
    compute_product_performance,
    compute_transaction_behaviour,
    compute_yearly_revenue,
    generate_business_insights,
)

NAVY = "#1B365D"
BLUE = "#2E86AB"
SLATE = "#475569"
TEAL = "#0F766E"
AMBER = "#D97706"
CORAL = "#DC2626"

st.set_page_config(
    page_title="Commerce360 | Business Intelligence & Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Clean, professional light styling with dark navy accents
st.markdown(
    f"""
    <style>
        .stApp {{
            background-color: #F8FAFC;
            color: #0F172A;
        }}
        h1, h2, h3 {{
            color: {NAVY};
            font-weight: 700;
        }}
        .kpi-card {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid {NAVY};
            border-radius: 8px;
            padding: 16px 18px;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
        }}
        .kpi-label {{
            font-size: 0.82rem;
            font-weight: 600;
            color: #64748B;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 6px;
        }}
        .kpi-value {{
            font-size: 1.65rem;
            font-weight: 700;
            color: {NAVY};
            line-height: 1.2;
        }}
        .kpi-sub {{
            font-size: 0.78rem;
            color: #64748B;
            margin-top: 4px;
        }}
        .insight-card {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 5px solid {BLUE};
            border-radius: 8px;
            padding: 16px 20px;
            margin-bottom: 14px;
        }}
        .source-note {{
            font-size: 0.82rem;
            color: #475569;
            background-color: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-radius: 6px;
            padding: 10px 14px;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def render_kpi_card(label: str, value: str, subtext: str = "") -> None:
    sub_html = f'<div class="kpi-sub">{subtext}</div>' if subtext else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=48, b=20),
        title_font=dict(size=15, color=NAVY),
        font=dict(color="#1E293B", size=12),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        hoverlabel=dict(bgcolor="#FFFFFF", font_size=12),
    )
    return fig


@st.cache_data(show_spinner="Loading Commerce360 dataset...")
def get_default_data() -> tuple[pd.DataFrame, pd.DataFrame, CleaningSummary, str]:
    cleaned_df, cancelled_df, summary = load_cleaned_data()
    if cleaned_df is not None and summary is not None:
        return cleaned_df, cancelled_df, summary, "Processed UCI Online Retail II (Cached)"

    raw_df, source_path = load_raw_dataset(auto_download=True)
    cleaned_df, cancelled_df, summary = clean_retail_data(raw_df, save_outputs=True)
    return cleaned_df, cancelled_df, summary, f"UCI Online Retail II ({source_path.name})"


@st.cache_data(show_spinner=False)
def get_product_filter_map(df: pd.DataFrame) -> dict[str, str]:
    """Build sorted 'StockCode | Description' -> StockCode map quickly."""
    top_desc = (
        df.groupby(["StockCode", "Description"])
        .size()
        .reset_index(name="cnt")
        .sort_values("cnt", ascending=False)
        .drop_duplicates("StockCode")
    )
    top_desc["Label"] = top_desc["StockCode"] + " | " + top_desc["Description"]
    top_desc = top_desc.sort_values("Label")
    return dict(zip(top_desc["Label"], top_desc["StockCode"]))


@st.cache_data(show_spinner=False)
def get_cached_sql_results(db_path_str: str) -> list[dict[str, object]]:
    return execute_all_queries(db_path=Path(db_path_str), save_report=False)


@st.cache_data(show_spinner="Computing analytics...")
def get_filtered_analytics(
    _cleaned_df: pd.DataFrame,
    _cancelled_df: pd.DataFrame,
    start_date_str: str,
    end_date_str: str,
    countries_key: tuple[str, ...],
    stock_codes_key: tuple[str, ...],
    source_key: str,
    total_valid_orders: int,
) -> dict[str, object]:
    """Filter data and compute EDA + RFM once per unique filter state."""
    filtered_df = _cleaned_df
    if start_date_str and end_date_str:
        start_d = pd.Timestamp(start_date_str)
        end_d = pd.Timestamp(end_date_str) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
        filtered_df = filtered_df.loc[
            (filtered_df["InvoiceDate"] >= start_d) & (filtered_df["InvoiceDate"] <= end_d)
        ]
    if countries_key:
        filtered_df = filtered_df.loc[filtered_df["Country"].isin(countries_key)]
    if stock_codes_key:
        filtered_df = filtered_df.loc[filtered_df["StockCode"].isin(stock_codes_key)]

    if filtered_df.empty:
        return {"empty": True}

    kpis = compute_overall_kpis(filtered_df)
    monthly_df = compute_monthly_trends(filtered_df)
    yearly_df = compute_yearly_revenue(filtered_df)
    prod_dict = compute_product_performance(filtered_df, top_n=10)
    cust_dict = compute_customer_analysis(filtered_df, top_n=10)
    geo_dict = compute_geographical_analysis(filtered_df, top_n=10)
    behaviour_dict = compute_transaction_behaviour(filtered_df)
    cancel_summary = compute_cancellation_analysis(_cancelled_df, total_valid_orders)
    rfm_df, rfm_segments = compute_rfm_segmentation(filtered_df)

    return {
        "empty": False,
        "kpis": kpis,
        "monthly_df": monthly_df,
        "yearly_df": yearly_df,
        "prod_dict": prod_dict,
        "cust_dict": cust_dict,
        "geo_dict": geo_dict,
        "behaviour_dict": behaviour_dict,
        "cancel_summary": cancel_summary,
        "rfm_df": rfm_df,
        "rfm_segments": rfm_segments,
    }


def main() -> None:
    st.title("Commerce360 | Business Intelligence & Analytics")
    st.caption(
        "End-to-End E-Commerce Sales, Customer Behaviour, Product Performance & RFM Intelligence | "
        f"Dataset Source: [UCI Machine Learning Repository – Online Retail II]({UCI_DATASET_PAGE})"
    )

    # Sidebar: Navigation & Data Upload Fallback
    with st.sidebar:
        st.header("Navigation")
        page = st.radio(
            "Select View",
            [
                "Executive Overview",
                "Sales Analytics",
                "Customer Analytics",
                "Product Analytics",
                "Data Quality",
                "Business Insights & SQL",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        st.subheader("Data Source & Upload")
        uploaded_file = st.file_uploader(
            "Upload CSV or Excel (.xlsx) override",
            type=["csv", "xlsx", "xls"],
            help="Optional: upload your own Online Retail CSV/Excel file if automatic UCI download is unavailable.",
        )

    # Load either uploaded dataset or default UCI dataset
    try:
        if uploaded_file is not None:
            raw_uploaded = load_uploaded_file(uploaded_file)
            cleaned_df, cancelled_df, summary = clean_retail_data(raw_uploaded, save_outputs=False)
            data_source_label = f"Uploaded File: {uploaded_file.name}"
        else:
            cleaned_df, cancelled_df, summary, data_source_label = get_default_data()
    except Exception as exc:
        st.error(
            f"Unable to load dataset automatically: {exc}\n\n"
            "Please upload the Online Retail II CSV or Excel file using the sidebar uploader."
        )
        st.stop()

    # Sidebar Interactive Filters
    with st.sidebar:
        st.caption(f"Active source: **{data_source_label}**")
        st.divider()
        st.subheader("Interactive Filters")

        min_date = cleaned_df["InvoiceDate"].min().date()
        max_date = cleaned_df["InvoiceDate"].max().date()
        date_range = st.date_input(
            "Date Range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
        )

        countries = sorted(cleaned_df["Country"].dropna().unique().tolist())
        selected_countries = st.multiselect(
            "Country (leave empty for all)",
            options=countries,
            default=[],
        )

        # Product filter using cached label map
        label_to_code = get_product_filter_map(cleaned_df)
        selected_prod_labels = st.multiselect(
            "Product (leave empty for all)",
            options=list(label_to_code.keys()),
            default=[],
        )
        selected_stock_codes = [label_to_code[lbl] for lbl in selected_prod_labels]

    start_str = str(date_range[0]) if isinstance(date_range, (tuple, list)) and len(date_range) == 2 else ""
    end_str = str(date_range[1]) if isinstance(date_range, (tuple, list)) and len(date_range) == 2 else ""

    analytics = get_filtered_analytics(
        cleaned_df,
        cancelled_df,
        start_str,
        end_str,
        tuple(sorted(selected_countries)),
        tuple(sorted(selected_stock_codes)),
        data_source_label,
        summary.final_valid_unique_invoices,
    )

    # Guard against empty filtered selection
    if analytics["empty"] and page != "Data Quality":
        st.warning(
            "No valid transactions match the current filter combination. "
            "Adjust the Date Range, Country, or Product filters in the sidebar."
        )
        st.stop()

    if not analytics["empty"]:
        kpis = analytics["kpis"]
        monthly_df = analytics["monthly_df"]
        yearly_df = analytics["yearly_df"]
        prod_dict = analytics["prod_dict"]
        cust_dict = analytics["cust_dict"]
        geo_dict = analytics["geo_dict"]
        behaviour_dict = analytics["behaviour_dict"]
        cancel_summary = analytics["cancel_summary"]
        rfm_df = analytics["rfm_df"]
        rfm_segments = analytics["rfm_segments"]
    else:
        cancel_summary = compute_cancellation_analysis(cancelled_df, summary.final_valid_unique_invoices)

    # =========================================================================
    # PAGE 1: EXECUTIVE OVERVIEW
    # =========================================================================
    if page == "Executive Overview":
        st.subheader("Executive Overview")
        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            render_kpi_card("Total Revenue", f"£{kpis['total_revenue']:,.2f}", "Valid non-cancelled sales")
        with c2:
            render_kpi_card("Total Orders", f"{kpis['total_orders']:,}", "Unique valid invoices")
        with c3:
            render_kpi_card("Total Customers", f"{kpis['unique_customers']:,}", "Identified Customer IDs")
        with c4:
            render_kpi_card("Units Sold", f"{kpis['total_units_sold']:,}", f"Avg {kpis['avg_basket_size']:.1f} units/order")
        with c5:
            render_kpi_card("Average Order Value", f"£{kpis['average_order_value']:,.2f}", "Revenue / Unique Orders")

        st.markdown("")
        col_left, col_right = st.columns(2)

        with col_left:
            fig_rev = px.area(
                monthly_df,
                x="YearMonth",
                y="Revenue",
                markers=True,
                title="Monthly Revenue Trend (£)",
                labels={"YearMonth": "Month", "Revenue": "Revenue (£)"},
                color_discrete_sequence=[NAVY],
            )
            fig_rev.update_traces(fillcolor="rgba(46, 134, 171, 0.18)")
            st.plotly_chart(style_plotly(fig_rev), width="stretch")

        with col_right:
            top_countries = geo_dict["top_countries"].sort_values("Revenue", ascending=True)
            fig_geo = px.bar(
                top_countries,
                x="Revenue",
                y="Country",
                orientation="h",
                title="Top 10 Countries by Revenue (£)",
                labels={"Revenue": "Revenue (£)", "Country": ""},
                text_auto=".2s",
                color_discrete_sequence=[BLUE],
            )
            st.plotly_chart(style_plotly(fig_geo), width="stretch")

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            top_prod = prod_dict["top_by_revenue"].sort_values("Revenue", ascending=True)
            top_prod["ShortDesc"] = top_prod["Description"].str.slice(0, 35)
            fig_prod = px.bar(
                top_prod,
                x="Revenue",
                y="ShortDesc",
                orientation="h",
                title="Top 10 Products by Revenue (£)",
                labels={"Revenue": "Revenue (£)", "ShortDesc": ""},
                hover_data=["StockCode", "UnitsSold", "RevenueSharePct"],
                color_discrete_sequence=[NAVY],
            )
            st.plotly_chart(style_plotly(fig_prod), width="stretch")

        with col_b2:
            fig_orders = px.line(
                monthly_df,
                x="YearMonth",
                y="Orders",
                markers=True,
                title="Monthly Order Volume Trend (Unique Invoices)",
                labels={"YearMonth": "Month", "Orders": "Unique Orders"},
                color_discrete_sequence=[TEAL],
            )
            st.plotly_chart(style_plotly(fig_orders), width="stretch")

        incomplete = monthly_df.loc[monthly_df["IsIncompleteMonth"], "YearMonth"].tolist()
        if incomplete:
            st.info(
                f"Note on incomplete months: **{', '.join(incomplete)}** contain fewer than 15 active transaction days "
                "(for example, the Online Retail II dataset concludes on December 9, 2011). Interpret terminal-month drops accordingly."
            )

    # =========================================================================
    # PAGE 2: SALES ANALYTICS
    # =========================================================================
    elif page == "Sales Analytics":
        st.subheader("Sales & Temporal Trend Analytics")

        c1, c2, c3 = st.columns(3)
        with c1:
            if not monthly_df.empty:
                best_m = monthly_df.loc[monthly_df["Revenue"].idxmax()]
                render_kpi_card("Peak Month (Revenue)", best_m["YearMonth"], f"£{best_m['Revenue']:,.2f} ({int(best_m['Orders']):,} orders)")
        with c2:
            complete_m = monthly_df.loc[~monthly_df["IsIncompleteMonth"]]
            if not complete_m.empty:
                low_m = complete_m.loc[complete_m["Revenue"].idxmin()]
                render_kpi_card("Lowest Full Month", low_m["YearMonth"], f"£{low_m['Revenue']:,.2f} (excludes partial months)")
        with c3:
            if not yearly_df.empty:
                top_yr = yearly_df.loc[yearly_df["Revenue"].idxmax()]
                render_kpi_card("Highest Revenue Year", str(int(top_yr["Year"])), f"£{top_yr['Revenue']:,.2f}")

        st.markdown("")
        s1, s2 = st.columns(2)
        with s1:
            fig_m_rev = px.bar(
                monthly_df,
                x="YearMonth",
                y="Revenue",
                title="Monthly Revenue (£)",
                labels={"YearMonth": "Month", "Revenue": "Revenue (£)"},
                color_discrete_sequence=[NAVY],
            )
            st.plotly_chart(style_plotly(fig_m_rev), width="stretch")

        with s2:
            mom_df = monthly_df.dropna(subset=["MoMGrowthPct"]).copy()
            mom_df["Direction"] = mom_df["MoMGrowthPct"].apply(lambda v: "Positive" if v >= 0 else "Negative")
            fig_mom = px.bar(
                mom_df,
                x="YearMonth",
                y="MoMGrowthPct",
                color="Direction",
                color_discrete_map={"Positive": TEAL, "Negative": CORAL},
                title="Month-over-Month Revenue Growth (%)",
                labels={"YearMonth": "Month", "MoMGrowthPct": "MoM Growth (%)"},
            )
            st.plotly_chart(style_plotly(fig_mom), width="stretch")

        s3, s4 = st.columns(2)
        with s3:
            fig_day = px.bar(
                behaviour_dict["by_day"],
                x="DayOfWeek",
                y="Orders",
                title="Orders by Day of the Week",
                labels={"DayOfWeek": "Day", "Orders": "Unique Orders"},
                hover_data=["Revenue", "UnitsSold"],
                color_discrete_sequence=[BLUE],
            )
            st.plotly_chart(style_plotly(fig_day), width="stretch")

        with s4:
            fig_hour = px.line(
                behaviour_dict["by_hour"],
                x="Hour",
                y="Orders",
                markers=True,
                title="Orders by Hour of the Day (24h)",
                labels={"Hour": "Hour of Day", "Orders": "Unique Orders"},
                hover_data=["Revenue"],
                color_discrete_sequence=[NAVY],
            )
            fig_hour.update_xaxes(dtick=1)
            st.plotly_chart(style_plotly(fig_hour), width="stretch")

        st.markdown("#### International Market Comparison (Excluding United Kingdom)")
        st.caption(
            "Because the retailer is UK-based, the United Kingdom accounts for the vast majority of sales. "
            "Excluding it reveals true international market performance."
        )
        intl_df = geo_dict["international_top"]
        if not intl_df.empty:
            fig_intl = px.bar(
                intl_df,
                x="Country",
                y="Revenue",
                color="AOV",
                title="Top 10 International Markets by Revenue & AOV (Excl. UK)",
                labels={"Revenue": "Revenue (£)", "AOV": "AOV (£)"},
                color_continuous_scale="Blues",
            )
            st.plotly_chart(style_plotly(fig_intl, height=360), width="stretch")

    # =========================================================================
    # PAGE 3: CUSTOMER ANALYTICS & RFM
    # =========================================================================
    elif page == "Customer Analytics":
        st.subheader("Customer Behaviour & RFM Segmentation")
        st.info(
            "Note: Transactions without a Customer ID (guest/anonymous checkouts) are excluded from customer-level "
            "KPIs and RFM segmentation, while remaining included in overall store revenue."
        )

        csum = cust_dict["summary"]
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_kpi_card("Unique Customers", f"{csum['unique_customers']:,}", "Identified accounts")
        with c2:
            render_kpi_card("Repeat Customers", f"{csum['repeat_customers']:,}", f"{csum['repeat_rate_pct']:.1f}% repeat rate")
        with c3:
            render_kpi_card("One-Time Customers", f"{csum['one_time_customers']:,}", f"{100 - csum['repeat_rate_pct']:.1f}% single order")
        with c4:
            render_kpi_card("Avg Revenue / Customer", f"£{csum['avg_revenue_per_customer']:,.2f}", f"Avg {csum['avg_orders_per_customer']:.2f} orders")

        st.markdown("")
        col_r1, col_r2 = st.columns(2)
        with col_r1:
            if not rfm_segments.empty:
                fig_seg = px.bar(
                    rfm_segments.sort_values("Customers", ascending=True),
                    x="Customers",
                    y="Segment",
                    orientation="h",
                    title="Customer Distribution Across RFM Segments",
                    text="CustomerSharePct",
                    labels={"Customers": "Customer Count", "Segment": ""},
                    color_discrete_sequence=[NAVY],
                )
                fig_seg.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                st.plotly_chart(style_plotly(fig_seg), width="stretch")

        with col_r2:
            if not rfm_segments.empty:
                fig_seg_rev = px.bar(
                    rfm_segments.sort_values("TotalRevenue", ascending=True),
                    x="TotalRevenue",
                    y="Segment",
                    orientation="h",
                    title="Total Revenue (£) by RFM Segment",
                    text="RevenueSharePct",
                    labels={"TotalRevenue": "Revenue (£)", "Segment": ""},
                    color_discrete_sequence=[BLUE],
                )
                fig_seg_rev.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                st.plotly_chart(style_plotly(fig_seg_rev), width="stretch")

        col_c1, col_c2 = st.columns(2)
        with col_c1:
            top_cust = cust_dict["top_customers"].sort_values("TotalRevenue", ascending=True)
            if not top_cust.empty:
                top_cust["CustomerLabel"] = "ID " + top_cust["CustomerID"].astype(str) + " (" + top_cust["Country"] + ")"
                fig_topc = px.bar(
                    top_cust,
                    x="TotalRevenue",
                    y="CustomerLabel",
                    orientation="h",
                    title="Top 10 Customers by Revenue (£)",
                    hover_data=["Orders", "AvgOrderValue"],
                    labels={"TotalRevenue": "Total Revenue (£)", "CustomerLabel": ""},
                    color_discrete_sequence=[TEAL],
                )
                st.plotly_chart(style_plotly(fig_topc), width="stretch")

        with col_c2:
            cust_table = cust_dict["customer_table"]
            if not cust_table.empty:
                cap = float(cust_table["TotalRevenue"].quantile(0.95))
                clipped = cust_table.loc[cust_table["TotalRevenue"] <= cap]
                fig_dist = px.histogram(
                    clipped,
                    x="TotalRevenue",
                    nbins=40,
                    title="Customer Revenue Distribution (up to 95th Percentile)",
                    labels={"TotalRevenue": "Customer Total Revenue (£)"},
                    color_discrete_sequence=[NAVY],
                )
                st.plotly_chart(style_plotly(fig_dist), width="stretch")

        with st.expander("RFM Scoring Methodology & Segment Summary Table", expanded=True):
            st.markdown(
                """
                - **Recency (R):** Days since last purchase relative to latest filtered transaction date + 1 day (quintile 5 = most recent).
                - **Frequency (F):** Count of unique valid invoices per customer (quintile 5 = highest frequency).
                - **Monetary (M):** Total valid revenue per customer (quintile 5 = highest spend).
                - **Segment Rules:** *Champions* (`R>=4, F>=4, M>=4`), *Loyal Customers* (`R>=3, F>=4`), *Potential Loyalists* (`R>=4, F in 2..3`), *New Customers* (`R>=4, F=1`), *At Risk* (`R<=2, F>=3`), *Hibernating* (`R<=2, F<=2`), *Needs Attention* (mid-tier).
                """
            )
            st.dataframe(rfm_segments, width="stretch", hide_index=True)

    # =========================================================================
    # PAGE 4: PRODUCT ANALYTICS
    # =========================================================================
    elif page == "Product Analytics":
        st.subheader("Product & SKU Performance Analytics")

        c1, c2, c3 = st.columns(3)
        all_prod = prod_dict["all_products"]
        with c1:
            render_kpi_card("Unique Products (SKUs)", f"{kpis['unique_products']:,}", "Active items in selection")
        with c2:
            top10_share = float(all_prod.head(10)["RevenueSharePct"].sum()) if not all_prod.empty else 0.0
            render_kpi_card("Top 10 SKU Share", f"{top10_share:.2f}%", "Share of total revenue")
        with c3:
            if not all_prod.empty:
                hero = all_prod.iloc[0]
                render_kpi_card("Top Revenue SKU", hero["StockCode"], f"£{hero['Revenue']:,.2f} ({hero['RevenueSharePct']:.2f}%)")

        st.markdown("")
        p1, p2 = st.columns(2)
        with p1:
            top_rev = prod_dict["top_by_revenue"].sort_values("Revenue", ascending=True)
            top_rev["ShortDesc"] = top_rev["Description"].str.slice(0, 34)
            fig_pr = px.bar(
                top_rev,
                x="Revenue",
                y="ShortDesc",
                orientation="h",
                title="Top 10 Products by Revenue (£)",
                hover_data=["StockCode", "UnitsSold", "RevenueSharePct"],
                labels={"Revenue": "Revenue (£)", "ShortDesc": ""},
                color_discrete_sequence=[NAVY],
            )
            st.plotly_chart(style_plotly(fig_pr), width="stretch")

        with p2:
            top_qty = prod_dict["top_by_quantity"].sort_values("UnitsSold", ascending=True)
            top_qty["ShortDesc"] = top_qty["Description"].str.slice(0, 34)
            fig_pq = px.bar(
                top_qty,
                x="UnitsSold",
                y="ShortDesc",
                orientation="h",
                title="Top 10 Products by Quantity Sold",
                hover_data=["StockCode", "Revenue", "AvgUnitPrice"],
                labels={"UnitsSold": "Units Sold", "ShortDesc": ""},
                color_discrete_sequence=[BLUE],
            )
            st.plotly_chart(style_plotly(fig_pq), width="stretch")

        p3, p4 = st.columns(2)
        with p3:
            pareto = all_prod.head(25).copy()
            pareto["CumulativeSharePct"] = pareto["RevenueSharePct"].cumsum().round(2)
            fig_par = go.Figure()
            fig_par.add_trace(
                go.Bar(x=pareto["StockCode"], y=pareto["Revenue"], name="Revenue (£)", marker_color=NAVY)
            )
            fig_par.add_trace(
                go.Scatter(
                    x=pareto["StockCode"],
                    y=pareto["CumulativeSharePct"],
                    name="Cumulative %",
                    yaxis="y2",
                    mode="lines+markers",
                    marker_color=AMBER,
                )
            )
            fig_par.update_layout(
                title="Top 25 Products Revenue Contribution & Cumulative Share (%)",
                yaxis=dict(title="Revenue (£)"),
                yaxis2=dict(title="Cumulative %", overlaying="y", side="right", range=[0, 100]),
            )
            st.plotly_chart(style_plotly(fig_par), width="stretch")

        with p4:
            scatter_df = all_prod.head(200)
            fig_scat = px.scatter(
                scatter_df,
                x="UnitsSold",
                y="Revenue",
                size="Orders",
                color="AvgUnitPrice",
                hover_name="Description",
                hover_data=["StockCode"],
                title="Product Performance Comparison (Top 200 SKUs)",
                labels={"UnitsSold": "Units Sold", "Revenue": "Revenue (£)", "AvgUnitPrice": "Avg Price (£)"},
                color_continuous_scale="Blues",
            )
            st.plotly_chart(style_plotly(fig_scat), width="stretch")

        st.markdown("#### High-Volume, Lower-Price Products (Top 10)")
        st.dataframe(prod_dict["high_vol_low_rev"], width="stretch", hide_index=True)

    # =========================================================================
    # PAGE 5: DATA QUALITY
    # =========================================================================
    elif page == "Data Quality":
        st.subheader("Data Quality & Cleaning Pipeline Audit")
        st.info(
            "Data Quality metrics reflect the full dataset cleaning pipeline prior to sidebar filtering, "
            "ensuring full transparency between raw records, excluded anomalies, and valid sales."
        )

        c1, c2, c3 = st.columns(3)
        with c1:
            render_kpi_card("Raw Records", f"{summary.original_rows:,}", f"{summary.original_columns} original columns")
        with c2:
            render_kpi_card("Cleaned Valid Records", f"{summary.final_valid_transactions:,}", f"{summary.final_valid_unique_invoices:,} unique invoices")
        with c3:
            retention = (summary.final_valid_transactions / summary.original_rows * 100.0) if summary.original_rows > 0 else 0.0
            render_kpi_card("Valid Record Retention", f"{retention:.2f}%", f"{summary.date_min[:10]} to {summary.date_max[:10]}")

        st.markdown("")
        d1, d2, d3, d4 = st.columns(4)
        with d1:
            render_kpi_card("Duplicates Removed", f"{summary.duplicate_rows_removed:,}", "Exact row duplicates")
        with d2:
            render_kpi_card("Cancelled Transactions", f"{summary.cancelled_transactions:,}", f"{summary.cancelled_unique_invoices:,} invoices ('C' prefix)")
        with d3:
            render_kpi_card("Invalid Records Removed", f"{summary.invalid_transactions_removed:,}", "Qty <= 0 or Price <= 0")
        with d4:
            render_kpi_card("Missing Customer IDs (Valid)", f"{summary.missing_customer_ids_in_valid:,}", "Retained for store revenue only")

        st.markdown("")
        q_left, q_right = st.columns(2)
        with q_left:
            missing_df = pd.DataFrame(
                [{"Column": k, "MissingCount": v} for k, v in summary.missing_values_raw.items()]
            ).sort_values("MissingCount", ascending=True)
            fig_miss = px.bar(
                missing_df,
                x="MissingCount",
                y="Column",
                orientation="h",
                title="Missing Values in Raw Dataset by Column",
                color_discrete_sequence=[CORAL],
            )
            st.plotly_chart(style_plotly(fig_miss, height=340), width="stretch")

        with q_right:
            waterfall_df = pd.DataFrame([
                {"Stage": "1. Original Raw Rows", "Rows": summary.original_rows},
                {"Stage": "2. After Deduplication", "Rows": summary.rows_after_deduplication},
                {"Stage": "3. Excl. Cancelled", "Rows": summary.rows_after_deduplication - summary.cancelled_transactions},
                {"Stage": "4. Final Valid Sales", "Rows": summary.final_valid_transactions},
            ])
            fig_wf = px.bar(
                waterfall_df,
                x="Stage",
                y="Rows",
                text_auto=",",
                title="Record Progression Through Cleaning Pipeline",
                color_discrete_sequence=[NAVY],
            )
            st.plotly_chart(style_plotly(fig_wf, height=340), width="stretch")

        if not cancel_summary["top_cancelled_countries"].empty:
            st.markdown("#### Top Countries by Cancelled Invoices (Preserved Separately)")
            st.dataframe(cancel_summary["top_cancelled_countries"], width="stretch", hide_index=True)

    # =========================================================================
    # PAGE 6: BUSINESS INSIGHTS & SQL EXPLORER
    # =========================================================================
    elif page == "Business Insights & SQL":
        st.subheader("Business Insights & Recommendations")
        insights = generate_business_insights(
            kpis=kpis,
            monthly_df=monthly_df,
            geo_dict=geo_dict,
            cust_dict=cust_dict,
            prod_dict=prod_dict,
            cancel_summary=cancel_summary,
        )

        for idx, ins in enumerate(insights, start=1):
            st.markdown(
                f"""
                <div class="insight-card">
                    <h4 style="margin:0 0 8px 0; color:{NAVY};">{idx}. {ins['title']}</h4>
                    <p style="margin:4px 0;"><strong>Finding:</strong> {ins['finding']}</p>
                    <p style="margin:4px 0;"><strong>Why It Matters:</strong> {ins['why_it_matters']}</p>
                    <p style="margin:4px 0;"><strong>Recommended Action:</strong> {ins['action']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.divider()
        st.subheader("SQLite Analytical Query Explorer")
        st.caption("All 12 SQLite-compatible analytical queries from `sql/analysis_queries.sql` executed directly against the database.")

        if not DB_PATH.exists():
            rfm_full, _ = compute_rfm_segmentation(cleaned_df)
            build_sqlite_database(cleaned_df, cancelled_df, rfm_full, db_path=DB_PATH)

        sql_results = get_cached_sql_results(str(DB_PATH))
        query_titles = [item["title"] for item in sql_results]
        selected_title = st.selectbox("Choose an analytical SQL query to inspect:", query_titles)
        selected_item = next(item for item in sql_results if item["title"] == selected_title)

        st.code(selected_item["sql"], language="sql")
        st.dataframe(selected_item["result"], width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
