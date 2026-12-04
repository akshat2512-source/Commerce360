# Commerce360 – End-to-End E-Commerce Data Analytics & Customer Intelligence Platform

## 1. Project Overview

**Commerce360** is an end-to-end e-commerce data analytics and customer intelligence platform built on real-world retail transaction logs. It transforms over **1.06 million raw order line items** into a reproducible data-cleaning pipeline, exploratory business diagnostics, an indexed **SQLite** analytical warehouse with 12 verified SQL queries, **RFM customer segmentation**, and an interactive multi-page **Streamlit + Plotly** business intelligence dashboard.

---

## 2. Business Problem

E-commerce managers often struggle to translate raw transactional logs into clear commercial decisions due to duplicate records, unseparated order cancellations, anonymous guest checkouts, and incomplete calendar periods. Without clean metrics and customer segmentation, teams cannot accurately evaluate revenue seasonality, product concentration, international export opportunities, or retention risk.

---

## 3. Project Objectives

1. Measure overall revenue, unique order volume, units sold, and Average Order Value (AOV).
2. Track monthly and yearly sales trajectories, Month-over-Month (MoM) growth, and incomplete-month caveats.
3. Evaluate product performance by revenue, unit volume, and Pareto contribution.
4. Profile domestic (UK) vs. international markets with country-level AOV benchmarks.
5. Quantify repeat purchase behaviour and segment customers using RFM scoring.
6. Isolate and audit cancelled invoices (`C`-prefixed) and data quality anomalies without silent data loss.

---

## 4. Dataset Source & Description

- **Source:** [UCI Machine Learning Repository – Online Retail II (ID: 502)](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- **Coverage:** Transactions from a UK-based non-store online giftware retailer spanning **December 1, 2009 to December 9, 2011** (mostly B2B wholesalers and retail buyers).
- **Schema (8 core fields):** `Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `Customer ID`, `Country`.
- **Fallback Support:** `src/data_loader.py` supports automatic downloading from UCI as well as manual `.csv` / `.xlsx` uploads directly inside the Streamlit sidebar.

---

## 5. Technologies Used

- **Programming & Analysis:** Python 3.12, Pandas, NumPy
- **Database & Querying:** SQLite 3, SQL (CTEs, Window Functions `DENSE_RANK()`, `LAG()`, `SUM() OVER (...)`)
- **Visualization & Dashboard:** Streamlit, Plotly, Matplotlib
- **Development:** Jupyter Notebook, Git, Automated Validation Tests

---

## 6. Project Architecture

```text
Commerce360/
│
├── data/
│   ├── raw/                        # Raw UCI dataset (auto-downloaded or manually uploaded)
│   └── processed/                  # Cleaned CSVs, cancelled CSV, and commerce360.db SQLite DB
│
├── notebooks/
│   └── exploratory_analysis.ipynb  # Interactive walkthrough of cleaning, EDA, RFM, and SQL
│
├── src/
│   ├── data_loader.py              # UCI download, CSV/multi-sheet Excel loader, upload handler
│   ├── data_cleaning.py            # Deduplication, cancellation split, validation, date features
│   ├── eda.py                      # KPIs, monthly/geo/product/customer/timing EDA & insights
│   ├── customer_segmentation.py    # Rank-quintile RFM scoring & deterministic segmentation
│   └── database.py                 # Indexed SQLite loader & SQL query runner
│
├── sql/
│   └── analysis_queries.sql        # 12 documented SQLite analytical queries
│
├── dashboard/
│   └── app.py                      # 6-page interactive Streamlit BI dashboard
│
├── outputs/
│   ├── charts/                     # Exported static PNG charts
│   └── reports/                    # cleaning_summary.json, eda_report.json, sql_query_outputs.md
│
├── tests/
│   └── test_pipeline.py            # Unit & integration tests for cleaning, KPIs, RFM, SQLite
│
├── run_pipeline.py                 # Single-command end-to-end execution script
├── INTERVIEW_PREPARATION.md        # Interview pitch, technical breakdown & Q&A
├── requirements.txt
└── README.md
```

---

## 7. Data-Cleaning Methodology

Implemented in [src/data_cleaning.py](file:///d:/coding/D%20A/src/data_cleaning.py) with every stage logged in [cleaning_summary.json](file:///d:/coding/D%20A/outputs/reports/cleaning_summary.json):

| Pipeline Stage | Record Count | Notes |
|---|---:|---|
| **Original Raw Dataset** | **1,067,371** | 9 columns (4,382 missing descriptions; 243,007 missing Customer IDs) |
| Exact Duplicates Removed | -34,335 | Deduplicated across the 8 core transaction columns (`1,033,036` remaining) |
| Cancelled Transactions Separated | -19,104 | `Invoice` beginning with `'C'` (`8,292` unique invoices) saved to `cancelled_transactions.csv` |
| Invalid Transactions Removed | -6,019 | Non-cancelled rows with `Quantity <= 0` or `UnitPrice <= 0` |
| **Final Valid Transactions** | **1,007,913** | **40,077 unique valid invoices** across **4,916 StockCodes** |
| Missing Customer IDs (in valid rows) | 228,488 | Retained for store-wide revenue/product/geo KPIs; excluded from customer & RFM analysis |

Derived columns: `Revenue = Quantity * UnitPrice`, `Year`, `Month`, `MonthName`, `YearMonth`, `Day`, `DayOfWeek`, `DayOfWeekNum`, `Hour`, and `HasCustomerID`.

---

## 8. EDA Methodology & Key Metrics

All metrics in [src/eda.py](file:///d:/coding/D%20A/src/eda.py) are computed from a single centralized source of truth:

- **Total Revenue:** `£20,476,260.45` (`£17,374,804.27` from identified customers; `15.15%` anonymous guest checkouts)
- **Total Orders:** `40,077` unique valid invoices
- **Total Units Sold:** `11,205,148` units (`279.59` units/order average basket size)
- **Average Order Value (AOV):** `Total Revenue / Unique Valid Invoices = £510.92`
- **Unique Identified Customers:** `5,878` (`£2,955.90` average lifetime spend; `6.29` average orders)
- **Repeat Purchase Rate:** `72.39%` (`4,255` repeat buyers vs. `1,623` one-time buyers)

---

## 9. SQL Analysis

[sql/analysis_queries.sql](file:///d:/coding/D%20A/sql/analysis_queries.sql) contains **12 SQLite-compatible queries** executed against `data/processed/commerce360.db` (indexed on `Invoice`, `StockCode`, `CustomerID`, `Country`, and `YearMonth`). Techniques demonstrated include:

- Aggregations (`SUM`, `COUNT(DISTINCT ...)`, `AVG`) & `HAVING` filters
- Common Table Expressions (`WITH ... AS`) for multi-step customer and Pareto calculations
- Window functions: `DENSE_RANK() OVER (PARTITION BY Country ORDER BY product_revenue DESC)`, `LAG()` for Month-over-Month revenue growth, and `SUM() OVER (ORDER BY ... ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)` for cumulative revenue share

Full verified query outputs are stored in [sql_query_outputs.md](file:///d:/coding/D%20A/outputs/reports/sql_query_outputs.md).

---

## 10. RFM Customer Segmentation

Implemented in [src/customer_segmentation.py](file:///d:/coding/D%20A/src/customer_segmentation.py) using rank-based quintiles (scores `1–5`) on identified customers (`HasCustomerID == True`) with reference date `2011-12-10`:

| RFM Segment | Customers | Customer Share | Avg Recency (days) | Avg Frequency | Avg Monetary (£) | Total Revenue (£) | Revenue Share |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Champions** | 1,289 | 21.93% | 19.7 | 17.15 | 9,169.61 | 11,819,626.87 | 68.03% |
| **Loyal Customers** | 708 | 12.04% | 83.9 | 7.77 | 2,677.45 | 1,895,631.37 | 10.91% |
| **At Risk** | 825 | 14.04% | 368.9 | 4.94 | 1,927.74 | 1,590,384.58 | 9.15% |
| **Potential Loyalists** | 711 | 12.10% | 25.6 | 2.59 | 1,145.29 | 814,304.39 | 4.69% |
| **Hibernating** | 1,526 | 25.96% | 458.7 | 1.25 | 429.52 | 655,444.68 | 3.77% |
| **Needs Attention** | 652 | 11.09% | 109.0 | 2.10 | 834.04 | 543,791.94 | 3.13% |
| **New Customers** | 167 | 2.84% | 29.6 | 1.00 | 333.06 | 55,620.42 | 0.32% |

---

## 11. Dashboard Features

Launch [dashboard/app.py](file:///d:/coding/D%20A/dashboard/app.py) (`Commerce360 | Business Intelligence & Analytics`) for six interactive pages:
1. **Executive Overview:** KPI cards, monthly revenue area chart, top countries, top products, monthly order volume.
2. **Sales Analytics:** Monthly revenue, MoM growth %, day-of-week & hourly order curves, non-UK international market comparison.
3. **Customer Analytics:** Repeat vs. one-time split, top customers, customer spend distribution, RFM segmentation charts & rule methodology.
4. **Product Analytics:** Top SKUs by revenue & quantity, Pareto cumulative curve, revenue vs. unit volume scatter, high-volume low-price SKUs.
5. **Data Quality:** Cleaning funnel audit, raw column missingness, and country-wise cancellation table.
6. **Business Insights & SQL:** Evidence-based recommendations + interactive SQLite query inspector.

Global sidebar filters (**Date Range**, **Country**, **Product**) dynamically update KPIs and charts with empty-selection safety guards, plus an optional CSV/Excel upload override.

---

## 12. Visual Outputs & Screenshots

Generated analytical charts from the real dataset:

### Monthly Revenue Trend
![Monthly Revenue Trend](outputs/charts/monthly_revenue_trend.png)

### Top 10 Products by Revenue
![Top 10 Products by Revenue](outputs/charts/top_10_products_revenue.png)

### Top 10 International Markets (Excluding UK)
![Top 10 International Countries](outputs/charts/top_10_international_countries.png)

### Order Timing Patterns (Day of Week & Hour)
![Order Timing Patterns](outputs/charts/order_timing_patterns.png)

### RFM Customer Segments
![RFM Segments](outputs/charts/rfm_segments.png)

---

## 13. Actual Key Findings & Business Recommendations

1. **Strong Q4 Seasonal Concentration:** Among full months, **November 2011** peaked at **£1,503,866.78** (`2,769` orders), nearly **2.9×** the lowest full month **February 2011** (`£522,545.56`). *Action:* Pre-build inventory and warehouse staffing 6–8 weeks ahead of October and run off-peak Q1/Q2 bundle campaigns.
2. **Domestic Dominance & High-AOV Export Markets:** **United Kingdom** generates **£17,410,196.12 (85.03%)** across `36,535` orders (AOV `£476.53`). Excluding the UK, **EIRE** (`£658,767.31`, AOV `£1,052.34`), **Netherlands** (`£554,038.09`, AOV `£2,429.99`), **Germany** (`£425,019.71`), and **France** (`£350,456.09`) lead exports. *Action:* Expand localized shipping and B2B wholesale tiers in top EU export markets.
3. **High Repeat Rate & Champion Concentration:** **72.39%** of identified customers (`4,255` of `5,878`) placed repeat orders. Furthermore, **1,289 Champions (21.93%)** generated **£11,819,626.87 (68.03% of identified revenue)**, while **825 At-Risk buyers** represent **£1,590,384.58** in historic spend. *Action:* Protect Champions with VIP account perks and launch targeted win-back offers for the 825 At-Risk accounts.
4. **Hero Merchandise vs. Operational StockCodes:** The top 10 StockCodes drive **10.28%** of total revenue, though operational codes (`M` Manual `£339,226.24`, `DOT` Postage `£309,854.11`, `POST` Postage `£125,682.42`) appear alongside merchandise. The #1 physical SKU is **`22423` (REGENCY CAKESTAND 3 TIER)** at **£330,590.32** (`26,478` units). *Action:* Separate non-merchandise fees in merchandising dashboards and maintain strict safety stock on top 20 physical SKUs.
5. **Cancellation & Guest-Checkout Leakage:** **8,292 cancelled invoices** (`17.14%` of attempted orders) represent **£1,462,797.75** in gross cancelled value, and **15.15%** of valid revenue (`£3,101,456.18`) lacks a Customer ID. *Action:* Add pre-dispatch confirmation on bulk orders and incentivize account registration at checkout.

---

## 14. Installation & How to Run

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the end-to-end data pipeline (clean, EDA, RFM, SQLite, reports, charts)
python run_pipeline.py

# 3. Run automated validation tests
python -c "from tests.test_pipeline import *; test_cleaning_and_kpis(); test_empty_filter_safety(); test_sqlite_and_queries(); print('ALL UNIT TESTS PASSED')"

# 4. Launch the interactive Streamlit dashboard
python -m streamlit run dashboard/app.py
```

---

## 15. Limitations & Future Improvements

- **Incomplete Terminal Month:** December 2011 ends on **December 9, 2011** (8 active days, `£637,808.33`), so raw December 2011 totals should not be compared directly against full months.
- **Unattributed Transactions:** `228,488` valid rows (`15.15%` of revenue) have no `Customer ID` and are excluded from RFM and repeat-rate calculations.
- **Non-Merchandise Codes:** Operational StockCodes (`M`, `DOT`, `POST`) are preserved in total invoice revenue; future work can add a `ProductCategory` dimension table to separate merchandise from shipping/adjustments.
- **Future Enhancements:** Cohort retention heatmaps by first-purchase month, automated anomaly alerts, and margin analysis once unit cost data is available.
