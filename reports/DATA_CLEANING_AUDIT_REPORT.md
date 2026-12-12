# Forensic Data Cleaning & Quality Audit Report

**Generated:** 2026-12-12T11:04:57.811735+00:00  
**Source Dataset:** Dunnhumby — *The Complete Journey* (`transaction_data.csv`, `product.csv`, `campaign_desc.csv`, `campaign_table.csv`)

## 1. Before-vs-After Data Quality Scorecard

| Data Quality Dimension | Raw Input State | Cleaned Production State | Action & Engineering Rule Applied |
| :--- | :---: | :---: | :--- |
| **Transaction Row Count** | 2,595,732 | 2,581,266 | Removed 14,466 invalid/duplicate records |
| **Exact Duplicate Records** | 0 | 0 | Exact multi-column deduplication (`drop_duplicates()`) |
| **Invalid Quantities (`<= 0`)** | 14,466 | 0 | Filtered non-positive line-item quantities per retail domain rules |
| **Missing `sales_value` Nulls** | 0 | 0 | Product-level segmented median imputation + `is_imputed_sales` flag |
| **Extreme Unit-Price Outliers** | 58,365 | 0 uncapped | IQR fence (`Q3 + 3*IQR = $8.96`) flagging & winsorization |
| **Product Category Standardization** | Mixed case / blanks | 44 clean depts | Trimmed whitespace, uppercased departments, mapped blanks to `UNCLASSIFIED` |

## 2. Engineered Financial & Attribution Features
- **`clean_sales_value`**: Outlier-adjusted net customer spend per line item (`$7,738,929.52` total).
- **`total_discount_cost`**: Combined absolute retail markdown + coupon discount (`$1,430,628.80` total).
- **`discount_depth_pct`**: Discount burn as a percentage of pre-discount gross sales value.
- **`is_targeted_campaign_tx`**: Binary attribution flag linking household purchases occurring inside assigned `[start_day, end_day]` campaign windows.
