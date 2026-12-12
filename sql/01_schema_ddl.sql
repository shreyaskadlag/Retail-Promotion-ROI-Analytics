-- ============================================================================
-- 01_schema_ddl.sql
-- Normalized Star Schema for Retail & Card-Spend Promotion ROI Analytics
-- Compatible with MySQL 8.0+ / PostgreSQL
-- ============================================================================

CREATE DATABASE IF NOT EXISTS retail_promo_roi;
USE retail_promo_roi;

DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS dim_campaign_table;
DROP TABLE IF EXISTS dim_campaign_desc;
DROP TABLE IF EXISTS dim_product;

-- Dimension 1: Product Master
CREATE TABLE dim_product (
    product_id INT PRIMARY KEY,
    manufacturer INT,
    department VARCHAR(50) NOT NULL,
    brand VARCHAR(30) NOT NULL,
    commodity_desc VARCHAR(100) NOT NULL,
    sub_commodity_desc VARCHAR(100),
    curr_size_of_product VARCHAR(50)
);

-- Dimension 2: Campaign Metadata
CREATE TABLE dim_campaign_desc (
    description VARCHAR(20) NOT NULL,
    campaign INT PRIMARY KEY,
    start_day INT NOT NULL,
    end_day INT NOT NULL,
    CHECK (end_day >= start_day)
);

-- Dimension 3: Household Campaign Targeting Bridge
CREATE TABLE dim_campaign_table (
    description VARCHAR(20) NOT NULL,
    household_key INT NOT NULL,
    campaign INT NOT NULL,
    PRIMARY KEY (household_key, campaign),
    CONSTRAINT fk_campaign_desc
        FOREIGN KEY (campaign) REFERENCES dim_campaign_desc(campaign)
        ON DELETE CASCADE
);

-- Fact Table: Line-Item Retail Transactions
CREATE TABLE fact_transactions (
    transaction_sk BIGINT AUTO_INCREMENT PRIMARY KEY,
    household_key INT NOT NULL,
    basket_id BIGINT NOT NULL,
    day INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    sales_value DECIMAL(10, 2) NOT NULL CHECK (sales_value >= 0),
    store_id INT NOT NULL,
    retail_disc DECIMAL(10, 2) DEFAULT 0.00,
    trans_time INT,
    week_no INT NOT NULL,
    coupon_disc DECIMAL(10, 2) DEFAULT 0.00,
    coupon_match_disc DECIMAL(10, 2) DEFAULT 0.00,
    INDEX idx_tx_household (household_key),
    INDEX idx_tx_product (product_id),
    INDEX idx_tx_day (day),
    INDEX idx_tx_week (week_no),
    INDEX idx_tx_basket (basket_id),
    CONSTRAINT fk_tx_product
        FOREIGN KEY (product_id) REFERENCES dim_product(product_id)
);
