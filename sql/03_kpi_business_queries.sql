-- ============================================================================
-- 03_kpi_business_queries.sql
-- Executive Promotional Lift, Margin Cannibalization & Cohort Velocity Queries
-- ============================================================================

USE retail_promo_roi;

-- QUERY 1: Promotional vs. Full-Price Revenue & Discount Burn Split
SELECT
    sale_type,
    COUNT(DISTINCT basket_id) AS total_orders,
    SUM(quantity) AS total_units_sold,
    ROUND(SUM(net_sales_value), 2) AS net_revenue,
    ROUND(SUM(total_discount_cost), 2) AS total_discount_given,
    ROUND(SUM(total_discount_cost) * 100.0 / NULLIF(SUM(gross_sales_value), 0), 2) AS discount_rate_pct
FROM vw_clean_transactions
GROUP BY sale_type;

-- QUERY 2: Department-Level Margin Bleeders & Pareto Revenue Rank
WITH dept_metrics AS (
    SELECT
        department,
        COUNT(DISTINCT basket_id) AS baskets,
        ROUND(SUM(net_sales_value), 2) AS net_sales,
        ROUND(SUM(total_discount_cost), 2) AS total_discount,
        ROUND(SUM(gross_sales_value), 2) AS gross_sales
    FROM vw_clean_transactions
    GROUP BY department
)
SELECT
    department,
    baskets,
    net_sales,
    total_discount,
    ROUND(total_discount * 100.0 / NULLIF(gross_sales, 0), 2) AS discount_burn_pct,
    ROUND(net_sales * 100.0 / SUM(net_sales) OVER (), 2) AS revenue_share_pct,
    RANK() OVER (ORDER BY net_sales DESC) AS revenue_rank
FROM dept_metrics
ORDER BY net_sales DESC;

-- QUERY 3: Campaign Incremental Lift (Targeted vs. Control Group Basket Value)
SELECT
    campaign,
    campaign_type,
    audience_group,
    active_households,
    total_baskets,
    ROUND(total_sales / NULLIF(total_baskets, 0), 2) AS avg_basket_value,
    ROUND(total_sales / NULLIF(active_households, 0), 2) AS avg_spend_per_household
FROM vw_campaign_lift
ORDER BY campaign, audience_group DESC;

-- QUERY 4: Pre-Campaign vs. During-Campaign vs. Post-Campaign Spend Velocity (LAG Window)
WITH household_phase_spend AS (
    SELECT
        ct.campaign,
        ct.household_key,
        CASE
            WHEN t.day BETWEEN (cd.start_day - 30) AND (cd.start_day - 1) THEN '1_Pre_Campaign'
            WHEN t.day BETWEEN cd.start_day AND cd.end_day THEN '2_During_Campaign'
            WHEN t.day BETWEEN (cd.end_day + 1) AND (cd.end_day + 30) THEN '3_Post_Campaign'
        END AS campaign_phase,
        SUM(t.net_sales_value) AS period_spend
    FROM dim_campaign_table ct
    JOIN dim_campaign_desc cd ON ct.campaign = cd.campaign
    JOIN vw_clean_transactions t ON ct.household_key = t.household_key
    WHERE t.day BETWEEN (cd.start_day - 30) AND (cd.end_day + 30)
    GROUP BY ct.campaign, ct.household_key, campaign_phase
),
phase_summary AS (
    SELECT
        campaign,
        campaign_phase,
        ROUND(AVG(period_spend), 2) AS avg_household_spend
    FROM household_phase_spend
    WHERE campaign_phase IS NOT NULL
    GROUP BY campaign, campaign_phase
)
SELECT
    campaign,
    campaign_phase,
    avg_household_spend,
    LAG(avg_household_spend) OVER (PARTITION BY campaign ORDER BY campaign_phase) AS prev_phase_spend,
    ROUND(
        (avg_household_spend - LAG(avg_household_spend) OVER (PARTITION BY campaign ORDER BY campaign_phase)) * 100.0 /
        NULLIF(LAG(avg_household_spend) OVER (PARTITION BY campaign ORDER BY campaign_phase), 0),
        2
    ) AS pct_change_vs_prev_phase
FROM phase_summary
ORDER BY campaign, campaign_phase;

-- QUERY 5: Top 10 High-ROI Promotional Commodities (Highest Net Promo Sales per $1 Discount)
WITH commodity_roi AS (
    SELECT
        department,
        commodity_desc,
        brand,
        SUM(CASE WHEN sale_type = 'Promotional' THEN net_sales_value ELSE 0 END) AS promo_sales,
        SUM(CASE WHEN sale_type = 'Full-Price' THEN net_sales_value ELSE 0 END) AS full_price_sales,
        SUM(total_discount_cost) AS total_discount_cost
    FROM vw_clean_transactions
    GROUP BY department, commodity_desc, brand
    HAVING promo_sales > 250 AND total_discount_cost > 0
)
SELECT
    department,
    commodity_desc,
    brand,
    ROUND(full_price_sales, 2) AS full_price_sales,
    ROUND(promo_sales, 2) AS promo_sales,
    ROUND(total_discount_cost, 2) AS discount_cost,
    ROUND(promo_sales / total_discount_cost, 2) AS promo_roi_multiple,
    DENSE_RANK() OVER (ORDER BY (promo_sales / total_discount_cost) DESC) AS roi_rank
FROM commodity_roi
LIMIT 10;
