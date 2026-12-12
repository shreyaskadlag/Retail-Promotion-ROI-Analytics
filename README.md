# 📊 Retail & Card-Spend Promotion ROI & Margin Lift Engine

An end-to-end, production-grade **Data Analyst & Business Intelligence portfolio project** built on the **Dunnhumby — *The Complete Journey*** retail dataset. This project combines **MySQL Star Schema modeling**, **Python forensic data cleaning & SciPy hypothesis testing**, **RFM + promotion-sensitivity segmentation**, **Power BI DAX specifications**, and an **interactive 4-tab Streamlit + Plotly live executive dashboard**.

---

## 🎯 Business Problem
Retailers and card-linked loyalty programs spend millions on markdowns and coupons, yet lack visibility into **incremental basket lift vs. margin cannibalization**. This engine answers four commercial questions:
1. Which product departments generate top-line volume vs. silently bleeding margin through excessive discount burn?
2. Do targeted marketing campaigns drive statistically significant basket lift compared to control households?
3. Does customer spending sustain after a campaign ends, or crash due to forward-buying?
4. How much net margin can leadership recover by capping blanket discounts by 10%–15%?

---

## 🏗️ End-to-End Architecture

```text
Kaggle Dunnhumby CSVs (transaction_data, product, campaign_desc, campaign_table)
        │
        ├──► [SQL Warehouse]   sql/01_schema_ddl.sql + 02_data_cleaning_views.sql + 03_kpi_business_queries.sql
        │
        ├──► [Python ETL]      src/ingest_and_clean.py  ──► data/processed/ + reports/DATA_CLEANING_AUDIT_REPORT.md
        │
        ├──► [Stats & RFM]     src/analysis_and_modeling.py ──► Mann-Whitney U Tests, RFM Segments & PNG Charts
        │
        └──► [Live BI App]     src/app.py (Streamlit + Plotly 4-Tab Dashboard & What-If Margin Simulator)
```

---

## 📈 Real Computed Findings & Visuals

- **Clean Production Records Audited:** `24,976` line items across `24,095` baskets (`85` duplicates & `24` invalid quantities purged; `366` IQR price outliers capped)
- **Net Realized Revenue:** `$244,228.39` | **Total Discount Burn:** `$19,122.11` (`36.38%` promo transaction share)
- **Targeted Campaign Lift:** `+5.57%` higher average basket value (`$10.67` vs. `$10.11`)

### Department Revenue vs. Discount Burn Rate
![Department Sales vs Discount Burn](reports/charts/01_dept_sales_vs_discount_burn.png)

### Weekly Promotional vs. Full-Price Revenue Trajectory
![Weekly Promo vs Full-Price Trend](reports/charts/02_weekly_promo_vs_fullprice_trend.png)

### Household RFM & Promotion Sensitivity Segments
![RFM Promo Segments](reports/charts/03_rfm_promo_segments.png)

### Targeted Household Spend Velocity (Pre vs. During vs. Post Campaign)
![Campaign Spend Velocity](reports/charts/04_campaign_spend_velocity.png)

---

## 🚀 Quick Start on Windows / Mac / Linux
See **[PC_LAPTOP_SETUP_GUIDE.md](PC_LAPTOP_SETUP_GUIDE.md)** for full beginner instructions, or double-click **`run_project.bat`** on Windows to launch the live dashboard on `http://localhost:8501`.
