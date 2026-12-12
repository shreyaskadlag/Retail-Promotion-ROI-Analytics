-- ============================================================================
-- 02_data_cleaning_views.sql
-- Reusable SQL Cleaning, Feature Engineering & BI Reporting Views
-- ============================================================================

USE retail_promo_roi;

-- View 1: Clean Standardized Fact Transactions with Engineered Financial Metrics
CREATE OR REPLACE VIEW vw_clean_transactions AS
SELECT
    t.household_key,
    t.basket_id,
    t.day,
    t.week_no,
    t.store_id,
    t.product_id,
    COALESCE(NULLIF(TRIM(UPPER(p.department)), ''), 'UNCLASSIFIED') AS department,
    COALESCE(NULLIF(TRIM(p.brand), ''), 'Unknown') AS brand,
    COALESCE(NULLIF(TRIM(UPPER(p.commodity_desc)), ''), 'GENERAL') AS commodity_desc,
    t.quantity,
    ROUND(t.sales_value, 2) AS net_sales_value,
    ROUND(ABS(COALESCE(t.retail_disc, 0)), 2) AS retail_discount_cost,
    ROUND(ABS(COALESCE(t.coupon_disc, 0)), 2) AS coupon_discount_cost,
    ROUND(ABS(COALESCE(t.retail_disc, 0)) + ABS(COALESCE(t.coupon_disc, 0)), 2) AS total_discount_cost,
    ROUND(t.sales_value + ABS(COALESCE(t.retail_disc, 0)) + ABS(COALESCE(t.coupon_disc, 0)), 2) AS gross_sales_value,
    CASE
        WHEN (COALESCE(t.retail_disc, 0) < 0 OR COALESCE(t.coupon_disc, 0) < 0) THEN 'Promotional'
        ELSE 'Full-Price'
    END AS sale_type
FROM fact_transactions t
LEFT JOIN dim_product p ON t.product_id = p.product_id
WHERE t.quantity > 0 AND t.sales_value >= 0;

-- View 2: Weekly Department Summary for Power BI / Tableau DirectQuery or Import
CREATE OR REPLACE VIEW vw_dept_weekly_promo AS
SELECT
    week_no,
    department,
    brand,
    sale_type,
    COUNT(DISTINCT basket_id) AS total_baskets,
    SUM(quantity) AS total_units,
    ROUND(SUM(net_sales_value), 2) AS net_sales,
    ROUND(SUM(total_discount_cost), 2) AS total_discount_cost,
    ROUND(SUM(gross_sales_value), 2) AS gross_sales
FROM vw_clean_transactions
GROUP BY week_no, department, brand, sale_type;

-- View 3: Targeted vs. Control Campaign Attribution Summary
CREATE OR REPLACE VIEW vw_campaign_lift AS
SELECT
    c.campaign,
    c.description AS campaign_type,
    c.start_day,
    c.end_day,
    CASE WHEN ct.household_key IS NOT NULL THEN 'Targeted (Promo)' ELSE 'Control (No Promo)' END AS audience_group,
    COUNT(DISTINCT t.household_key) AS active_households,
    COUNT(DISTINCT t.basket_id) AS total_baskets,
    ROUND(SUM(t.net_sales_value), 2) AS total_sales,
    ROUND(SUM(t.total_discount_cost), 2) AS discount_given
FROM dim_campaign_desc c
JOIN vw_clean_transactions t ON t.day BETWEEN c.start_day AND c.end_day
LEFT JOIN dim_campaign_table ct ON c.campaign = ct.campaign AND t.household_key = ct.household_key
GROUP BY c.campaign, c.description, c.start_day, c.end_day, audience_group;
