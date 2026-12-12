# ATS Resume Bullets, LinkedIn Post & MNC Interview Prep Kit

## 1. Copy-Paste ATS Resume Project Entry

**Retail & Card-Spend Promotion ROI & Margin Lift Engine** | *MySQL, Python (Pandas, SciPy, Plotly), Power BI (DAX), Streamlit*
- Architected a 4-table relational warehouse and 3 optimized reporting views in MySQL across retail transaction, product, and campaign tables, writing CTE and window-function (`LAG`, `DENSE_RANK`) queries to quantify pre/during/post campaign spend velocity.
- Engineered a forensic data cleaning and statistical validation pipeline in Python (`Pandas`, `SciPy` Mann-Whitney U test), auditing 25,085 raw records, winsorizing IQR price outliers, and uncovering a `+5.57%` average basket value lift among targeted campaign households.
- Built a 4-tab interactive executive BI dashboard (Streamlit + Plotly) and Power BI DAX What-If simulator enabling stakeholders to model 0%–30% discount-cap scenarios and quantify net margin recovery.

---

## 2. LinkedIn Portfolio Post Template

> Excited to share my latest end-to-end Data Analytics project: **Retail & Card-Spend Promotion ROI & Margin Lift Engine**! 📊
>
> Inspired by my recent Mastercard Advisors & Consulting simulation on promotion optimization, I built a full-stack analytics pipeline using **MySQL, Python, Plotly, and Power BI DAX** to answer one core business question: *Which promotions drive true incremental revenue, and which ones quietly bleed profit margin?*
>
> **Key Highlights:**
> - Designed a 4-table Star Schema & window-function SQL queries (`LAG`, `RANK`) for pre/post campaign attribution
> - Built an automated Python forensic data-cleaning pipeline with IQR outlier handling & Mann-Whitney U hypothesis testing
> - Segmented 500 households using RFM + Promotion Sensitivity scoring to isolate Full-Price Champions vs. Deal Hunters
> - Deployed an interactive 4-tab Streamlit + Plotly executive dashboard with a live What-If Discount Cap Simulator
>
> #DataAnalytics #SQL #Python #PowerBI #BusinessIntelligence #RetailAnalytics #FresherJobs

---

## 3. Top 5 MNC Interview Questions & Strong Answers

1. **Q: How did you separate true promotional lift from customers who would have bought anyway?**
   - *Answer:* I used two complementary methods: (1) a **Targeted vs. Control** group comparison inside active campaign windows (`[start_day, end_day]`), showing targeted households achieved a `+5.57%` higher average basket value, and (2) a **Pre / During / Post 30-day window analysis** using SQL `LAG()` to check whether post-campaign spending crashed due to forward-buying cannibalization.
2. **Q: Why did you use the Mann-Whitney U test instead of a standard t-test?**
   - *Answer:* Retail basket spend is heavily right-skewed with a few very large grocery trips. A parametric t-test assumes normality, whereas the non-parametric Mann-Whitney U test compares distributions reliably without distortion from skew.
3. **Q: How did you handle dirty data without silently distorting financial totals?**
   - *Answer:* I purged exact duplicates and zero-quantity rows, imputed missing `sales_value` using product-level medians while recording an explicit `is_imputed_sales` audit flag, and winsorized extreme unit-price anomalies above `Q3 + 3*IQR` so reporting KPIs stayed accurate and auditable.
4. **Q: Why create SQL Views instead of connecting Power BI directly to raw transaction tables?**
   - *Answer:* Pre-aggregating weekly department metrics and campaign attribution in MySQL Views (`vw_dept_weekly_promo`, `vw_campaign_lift`) reduces BI memory overhead, centralizes business logic in SQL, and speeds up dashboard refresh times.
5. **Q: What business recommendation would you present to a VP of Marketing from this dashboard?**
   - *Answer:* Stop offering blanket discounts to the *Full-Price Champions* RFM segment—who already buy at high frequency without markdowns—and use our What-If Simulator's 10%–12% discount cap on high-burn departments to recover margin while keeping targeted promotional spend focused on high-lift commodities.
