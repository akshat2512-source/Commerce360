# Commerce360 – Data Analyst Interview Preparation Guide

Prepared for **Associate Analyst / Data Analyst** interviews (e.g., Rudder Analytics). Every number and method below matches the actual implemented codebase and verified outputs on the UCI Online Retail II dataset.

---

## 1. 60-Second Project Introduction

> "I built **Commerce360**, an end-to-end e-commerce analytics and customer intelligence platform using over **1.06 million real retail transactions** from the UCI Online Retail II dataset. I engineered a reproducible Python cleaning pipeline that removed **34,335 duplicates**, separated **8,292 cancelled invoices** for standalone leakage analysis, and standardized **1,007,913 valid transactions** generating **£20.48 million** in revenue. Next, I loaded the cleaned data into an indexed **SQLite** database and wrote **12 SQL queries** using CTEs and window functions like `DENSE_RANK()` and `LAG()` to track Month-over-Month growth and product rankings. I also implemented **RFM customer segmentation** across **5,878 identified buyers**, discovering that **21.9% Champions** generate **68.0% of identified customer revenue**. Finally, I surfaced all KPIs, filters, data-quality audits, and insights in a 6-page interactive **Streamlit + Plotly** dashboard."

---

## 2. Business Problem

Retail and B2B e-commerce managers often look at raw transaction exports that mix completed sales, credit cancellations, zero-price adjustments, duplicates, and guest checkouts. That leads to inaccurate revenue reporting, missed seasonal inventory planning, and no visibility into which customers are high-value Champions versus At-Risk of churning. Commerce360 solves this by creating a single clean analytical pipeline that turns raw order lines into actionable revenue, product, geographic, and retention intelligence.

---

## 3. Why This Dataset Was Selected

- **Scale & Realism:** The UCI Online Retail II dataset has **1,067,371 rows** spanning two full years (`2009-12-01` to `2011-12-09`), large enough to test indexing, memory efficiency, and real-world data messiness.
- **Rich Analytical Edge Cases:** It includes real credit cancellations (`C`-prefixed invoices), missing `Customer ID`s (`228,488` valid rows), non-merchandise operational codes (`M`, `DOT`, `POST`), extreme B2B wholesale buyers, and an incomplete final month (`Dec 2011` ends on Dec 9).

---

## 4. Explanation of Data-Cleaning Decisions

1. **Deduplication First:** Removed **34,335 exact duplicate rows** across the 8 core transaction columns so repeated log entries do not inflate revenue.
2. **Cancelled Invoices Separated, Not Ignored:** Invoices starting with `'C'` (**19,104 rows / 8,292 invoices**) were excluded from normal sales KPIs so they don't understate gross sales or distort AOV, but saved into `cancelled_transactions.csv` and a dedicated SQLite table to measure cancellation rate (**17.14%** of attempted orders, **£1,462,797.75** cancelled value).
3. **Invalid Non-Cancelled Rows Excluded:** Removed **6,019 rows** where `Quantity <= 0` or `UnitPrice <= 0` (damaged goods, write-offs, zero-price adjustments).
4. **Nuanced Handling of Missing Customer IDs:** Rather than dropping **228,488 valid sales rows** missing `Customer ID` (which represent **15.15% / £3.10M** of valid revenue), I added a `HasCustomerID` flag. Store-wide revenue, product, and country metrics include all valid rows, while customer-level KPIs and RFM filter strictly to `HasCustomerID == True`.
5. **No Silent Drops:** Every exclusion count is exported to `cleaning_summary.json` and displayed on the dashboard's **Data Quality** page.

---

## 5. How Revenue and Average Order Value (AOV) Are Calculated

- **Line-Item Revenue:** `Revenue = Quantity * UnitPrice`
- **Total Revenue:** Sum of `Revenue` across all `1,007,913` cleaned valid rows (`£20,476,260.45`).
- **Total Orders:** `COUNT(DISTINCT Invoice)` (`40,077` unique valid invoices) — **never** `COUNT(*)` row count, because one invoice contains multiple product line items.
- **Average Order Value (AOV):** `Total Revenue / Number of Unique Valid Invoices` (`£20,476,260.45 / 40,077 = £510.92`).
- **Average Revenue per Customer:** `Identified Customer Revenue / Unique Identified Customers` (`£17,374,804.27 / 5,878 = £2,955.90`).

---

## 6. SQL Joins, CTEs, and Window Functions Used

In `sql/analysis_queries.sql` (SQLite 3):
- **CTEs (`WITH ... AS`):** Used in Query 6 (repeat customer percentage), Query 7 (Pareto cumulative share), Query 8 (top products per country), Query 9 (MoM growth), and Query 10 (customers spending above average).
- **`INNER JOIN` & `CROSS JOIN`:** Used in Query 8 (`INNER JOIN top_countries` to restrict ranking to top 5 markets) and Queries 7 & 10 (`CROSS JOIN` single-row grand-total / average-spend CTEs).
- **`DENSE_RANK() OVER (PARTITION BY Country ORDER BY product_revenue DESC)`:** Ranks products within each top country cleanly without gaps on ties (Query 8).
- **`LAG(monthly_revenue) OVER (ORDER BY Year, Month)`:** Retrieves the previous month's revenue in the same row to calculate Month-over-Month % growth (Query 9).
- **`SUM(...) OVER (ORDER BY ... ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`:** Computes running cumulative revenue percentage for Pareto SKU analysis (Query 7).

---

## 7. Explanation of RFM Analysis

RFM scores customers along three behavioural dimensions:
- **Recency (R):** Days between a customer's last purchase and `reference_date` (`max_date + 1 day = 2011-12-10`). Fewer days = better (`R_Score = 5`).
- **Frequency (F):** Number of unique valid invoices placed by the customer. Higher count = better (`F_Score = 5`).
- **Monetary (M):** Total valid revenue spent by the customer. Higher spend = better (`M_Score = 5`).

I assigned `1–5` scores using **rank-based quintiles** (`rank(method="first")` + `pd.qcut`) so tied values (like many 1-order customers) never cause bin-edge collisions. Deterministic rule thresholds then map scores to 7 segments: **Champions** (`1,289` buyers, `68.03%` of identified revenue), **Loyal Customers**, **Potential Loyalists**, **New Customers**, **At Risk** (`825` buyers with `£1.59M` historic revenue), **Hibernating**, and **Needs Attention**.

---

## 8. Five Important Business Insights from Actual Results

1. **Q4 Holiday Peak vs. Q1 Lull:** November 2011 was the highest full month (`£1,503,866.78`, `2,769` orders), whereas February 2011 was the lowest (`£522,545.56`).
2. **UK Domestic Dependence + Export High-AOV Opportunity:** UK drives `85.03%` of revenue (`£17.41M`, AOV `£476.53`), while Netherlands (`£554k`, AOV `£2,429.99`) and EIRE (`£659k`, AOV `£1,052.34`) exhibit much larger wholesale basket values.
3. **Strong B2B-Like Retention:** `72.39%` (`4,255` of `5,878`) of identified customers are repeat buyers, averaging `6.29` orders.
4. **Pareto Value in RFM Champions:** `21.93%` of customers (`Champions`) account for `68.03%` (`£11.82M`) of customer-attributed revenue.
5. **Cancellation Leakage & Operational SKUs:** `8,292` cancelled invoices represent `£1.46M` in gross cancelled value (`17.14%` of attempted orders), and operational codes (`M`, `DOT`, `POST`) appear in top StockCodes alongside physical hero SKU `22423` (`REGENCY CAKESTAND 3 TIER`, `£330,590.32`).

---

## 9. Five Technical Challenges & Solutions

1. **Challenge:** `online_retail_II` has 1M+ rows, making repeated Excel parsing slow in a web UI.  
   **Solution:** Cached parsed raw CSV and pre-saved cleaned CSVs plus an indexed SQLite database (`commerce360.db`), cutting dashboard load time from ~60s to ~2s.
2. **Challenge:** `pd.qcut` throws duplicate bin-edge errors on skewed Frequency data where many customers have `Frequency = 1`.  
   **Solution:** Used `series.rank(method="first")` prior to `pd.qcut` and added a small-sample fallback when sidebar filters return fewer than 5 customers.
3. **Challenge:** Same `StockCode` sometimes appears with slight `Description` variations.  
   **Solution:** Mapped each `StockCode` to its modal (most frequent) `Description` before product aggregation so SKUs are never double-counted.
4. **Challenge:** Keeping Python dashboard numbers and SQLite query results 100% consistent.  
   **Solution:** Loaded the exact `cleaned_transactions.csv` into SQLite and wrote a unit test asserting `Query 1 total_revenue == compute_overall_kpis()["total_revenue"]`.
5. **Challenge:** Dashboard crashes when users select incompatible Date/Country/Product filter combinations returning 0 rows.  
   **Solution:** Added empty-DataFrame guards across all `src/eda.py` and `src/customer_segmentation.py` functions plus a clean `st.warning` + `st.stop()` guard in Streamlit.

---

## 10. Ten Likely Data Analyst Interview Questions & Answers

1. **Why did you use `COUNT(DISTINCT Invoice)` instead of `COUNT(*)` for order counts?**  
   *Answer:* Each row in Online Retail II is a **line item** (one product within an invoice), not an order. Counting rows would multiply order counts by basket size and severely underestimate AOV.
2. **Why did you keep rows with missing `Customer ID` instead of dropping them?**  
   *Answer:* Those `228,488` valid rows represent `£3.10M` (`15.15%`) of real store revenue. Dropping them would under-report store revenue and product sales, so I flagged them with `HasCustomerID` and excluded them only from customer/RFM analyses.
3. **How did you handle December 2011 looking lower than November 2011?**  
   *Answer:* I checked active transaction days per month and flagged months with `< 15` active days (`IsIncompleteMonth`). December 2011 only contains data through Dec 9 (`8` active days), so it is explicitly excluded from "lowest full month" comparisons.
4. **What is the difference between `RANK()` and `DENSE_RANK()` in your SQL?**  
   *Answer:* Both assign identical ranks to ties, but `RANK()` skips subsequent rank numbers (`1, 2, 2, 4`) whereas `DENSE_RANK()` leaves no gaps (`1, 2, 2, 3`), which is cleaner when filtering `WHERE country_rank <= 3`.
5. **Why does `M` (Manual) or `DOT` (DOTCOM POSTAGE) appear in top revenue StockCodes?**  
   *Answer:* Real retail ERP exports include postage charges and manual fee adjustments as StockCodes. Keeping them preserves invoice totals, while flagging non-merchandise codes reveals `22423 - REGENCY CAKESTAND 3 TIER` (`£330,590.32`) as the top physical product.
6. **How did you avoid division-by-zero errors in SQLite MoM growth?**  
   *Answer:* Using `NULLIF(LAG(monthly_revenue) OVER (...), 0)` in the denominator returns `NULL` safely for the first month or zero-revenue baseline periods.
7. **Why exclude the United Kingdom in a separate geographic chart?**  
   *Answer:* Because the store is UK-based (`85.03%` of revenue), including the UK compresses the axis of all other countries. A dedicated international chart surfaces high-AOV markets like Netherlands (`£2,429.99` AOV) and EIRE (`£1,052.34` AOV).
8. **How would you prevent data leakage or stale data in production?**  
   *Answer:* Schedule incremental daily ingestion into SQLite/Postgres, run automated schema & cleaning summary assertions (similar to `tests/test_pipeline.py`), and alert if duplicate or cancellation rates spike unexpectedly.
9. **Which RFM segment would you target first with a limited marketing budget?**  
   *Answer:* **At Risk** (`825` high-frequency historical buyers with `£1,590,384.58` past spend and avg recency `368.9` days) for immediate win-back ROI, paired with VIP retention for **Champions** (`£11.82M`).
10. **What would be your next analytical step if you had cost and marketing-channel data?**  
    *Answer:* Compute **gross margin per SKU** (revenue minus COGS) instead of gross revenue alone, and link Customer IDs to acquisition channels to compare **CAC vs. LTV** across RFM segments.
