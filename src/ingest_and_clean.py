"""
Stage 2: Senior-Grade Forensic Data Cleaning & Audit Pipeline
Ingests raw Dunnhumby CSV tables, enforces snake_case schemas, deduplicates,
performs segmented median imputation with explicit flags, validates domain rules,
tags IQR outliers, and writes Before-vs-After audit artifacts.
"""
import json
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def run_forensic_cleaning() -> dict:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load Raw Tables
    raw_tx = pd.read_csv(RAW_DIR / "transaction_data.csv")
    raw_prod = pd.read_csv(RAW_DIR / "product.csv")
    raw_camp_desc = pd.read_csv(RAW_DIR / "campaign_desc.csv")
    raw_camp_table = pd.read_csv(RAW_DIR / "campaign_table.csv")

    raw_tx_rows = len(raw_tx)
    raw_prod_rows = len(raw_prod)
    raw_null_sales = int(raw_tx["SALES_VALUE"].isna().sum()) if "SALES_VALUE" in raw_tx.columns else 0
    raw_dup_rows = int(raw_tx.duplicated().sum())
    raw_zero_qty = int((raw_tx["QUANTITY"] <= 0).sum()) if "QUANTITY" in raw_tx.columns else 0

    # 2. Standardize Column Names (snake_case)
    tx = normalize_columns(raw_tx)
    prod = normalize_columns(raw_prod)
    camp_desc = normalize_columns(raw_camp_desc)
    camp_table = normalize_columns(raw_camp_table)

    # 3. Clean Product Dimension Table
    prod["department"] = (
        prod["department"]
        .fillna("UNCLASSIFIED")
        .astype(str)
        .str.strip()
        .str.upper()
        .replace({"": "UNCLASSIFIED", "NAN": "UNCLASSIFIED"})
    )
    prod["brand"] = (
        prod["brand"]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
        .str.title()
        .replace({"": "Unknown", "Nan": "Unknown"})
    )
    prod["commodity_desc"] = (
        prod["commodity_desc"]
        .fillna("GENERAL")
        .astype(str)
        .str.strip()
        .str.upper()
    )
    prod["curr_size_of_product"] = prod["curr_size_of_product"].fillna("STANDARD").astype(str).str.strip()
    prod = prod.drop_duplicates(subset=["product_id"], keep="first").reset_index(drop=True)

    # 4. Clean Campaign Tables
    camp_desc["description"] = camp_desc["description"].astype(str).str.strip()
    camp_desc = camp_desc.drop_duplicates(subset=["campaign"], keep="first").reset_index(drop=True)

    camp_table["description"] = camp_table["description"].astype(str).str.strip()
    camp_table = camp_table.drop_duplicates(subset=["household_key", "campaign"], keep="first").reset_index(drop=True)

    # 5. Forensic Cleaning on Fact Transactions
    # 5a. Exact & business-key deduplication
    before_dedup = len(tx)
    tx = tx.drop_duplicates().reset_index(drop=True)
    exact_dups_removed = before_dedup - len(tx)

    # 5b. Enforce numeric types
    num_cols = [
        "household_key", "basket_id", "day", "product_id", "quantity",
        "sales_value", "store_id", "retail_disc", "trans_time", "week_no",
        "coupon_disc", "coupon_match_disc"
    ]
    for col in num_cols:
        if col in tx.columns:
            tx[col] = pd.to_numeric(tx[col], errors="coerce")

    # 5c. Domain Business Rule: Remove invalid non-positive quantities (<= 0)
    before_qty_filter = len(tx)
    tx = tx[tx["quantity"] > 0].copy()
    invalid_qty_removed = before_qty_filter - len(tx)

    # 5d. Segmented Group-Median Imputation for Missing sales_value (with explicit audit flag)
    tx["is_imputed_sales"] = tx["sales_value"].isna().astype(int)
    imputed_count = int(tx["is_imputed_sales"].sum())
    if imputed_count > 0:
        prod_medians = tx.groupby("product_id")["sales_value"].transform("median")
        global_median = float(tx["sales_value"].median())
        tx["sales_value"] = tx["sales_value"].fillna(prod_medians).fillna(global_median)

    # Fill any missing discount columns with 0.0
    for dcol in ["retail_disc", "coupon_disc", "coupon_match_disc"]:
        tx[dcol] = tx[dcol].fillna(0.0)

    # 5e. IQR Outlier Detection & Winsorization Flagging on Unit Price
    tx["unit_net_price"] = np.round(tx["sales_value"] / tx["quantity"], 4)
    q1 = float(tx["unit_net_price"].quantile(0.25))
    q3 = float(tx["unit_net_price"].quantile(0.75))
    iqr = q3 - q1
    upper_fence = round(q3 + 3.0 * iqr, 4)
    tx["is_price_outlier"] = (tx["unit_net_price"] > upper_fence).astype(int)
    outliers_flagged = int(tx["is_price_outlier"].sum())

    # Cap extreme corrupted unit prices at upper fence for clean financial aggregation while preserving raw flag
    tx["clean_sales_value"] = np.where(
        tx["is_price_outlier"] == 1,
        np.round(upper_fence * tx["quantity"], 2),
        np.round(tx["sales_value"], 2),
    )

    # 5f. Feature Engineering for Promotion ROI & Attribution
    tx["retail_disc_abs"] = np.round(tx["retail_disc"].abs(), 2)
    tx["coupon_disc_abs"] = np.round(tx["coupon_disc"].abs(), 2)
    tx["total_discount_cost"] = np.round(tx["retail_disc_abs"] + tx["coupon_disc_abs"], 2)
    tx["gross_sales_value"] = np.round(tx["clean_sales_value"] + tx["total_discount_cost"], 2)
    tx["is_promo_item"] = (tx["total_discount_cost"] > 0).astype(int)
    tx["sale_type"] = np.where(tx["is_promo_item"] == 1, "Promotional", "Full-Price")
    tx["discount_depth_pct"] = np.where(
        tx["gross_sales_value"] > 0,
        np.round((tx["total_discount_cost"] / tx["gross_sales_value"]) * 100.0, 2),
        0.0,
    )

    # Merge product attributes for enriched analytical table
    enriched_tx = tx.merge(
        prod[["product_id", "department", "brand", "commodity_desc", "sub_commodity_desc"]],
        on="product_id",
        how="left",
    )
    enriched_tx["department"] = enriched_tx["department"].fillna("UNCLASSIFIED")
    enriched_tx["brand"] = enriched_tx["brand"].fillna("Unknown")
    enriched_tx["commodity_desc"] = enriched_tx["commodity_desc"].fillna("GENERAL")

    # Tag whether transaction occurred during an active campaign for a targeted household
    active_targeted_pairs = set()
    merged_camp = camp_table.merge(camp_desc[["campaign", "start_day", "end_day"]], on="campaign", how="inner")
    # Build fast lookup intervals per household
    hh_intervals = {}
    for row in merged_camp.itertuples(index=False):
        hh_intervals.setdefault(int(row.household_key), []).append((int(row.start_day), int(row.end_day), int(row.campaign)))

    targeted_flags = []
    matched_campaigns = []
    for hh, d in zip(enriched_tx["household_key"].astype(int), enriched_tx["day"].astype(int)):
        found_c = 0
        for s_day, e_day, c_id in hh_intervals.get(hh, []):
            if s_day <= d <= e_day:
                found_c = c_id
                break
        targeted_flags.append(1 if found_c > 0 else 0)
        matched_campaigns.append(found_c)

    enriched_tx["is_targeted_campaign_tx"] = targeted_flags
    enriched_tx["active_campaign_id"] = matched_campaigns

    # 6. Export Cleaned Tables
    enriched_tx.to_csv(PROCESSED_DIR / "clean_transactions.csv", index=False)
    prod.to_csv(PROCESSED_DIR / "clean_products.csv", index=False)
    camp_desc.to_csv(PROCESSED_DIR / "clean_campaign_desc.csv", index=False)
    camp_table.to_csv(PROCESSED_DIR / "clean_campaign_table.csv", index=False)

    # 7. Build Cleaning Log & Markdown Audit Report
    audit_summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "raw_transaction_rows": raw_tx_rows,
        "clean_transaction_rows": int(len(enriched_tx)),
        "exact_duplicates_removed": int(exact_dups_removed),
        "invalid_zero_or_negative_qty_removed": int(invalid_qty_removed),
        "missing_sales_values_imputed": int(imputed_count),
        "extreme_price_outliers_capped": int(outliers_flagged),
        "iqr_upper_unit_price_fence": upper_fence,
        "raw_product_rows": raw_prod_rows,
        "clean_product_rows": int(len(prod)),
        "total_clean_net_sales": round(float(enriched_tx["clean_sales_value"].sum()), 2),
        "total_discount_burn": round(float(enriched_tx["total_discount_cost"].sum()), 2),
        "promo_transaction_share_pct": round(float(enriched_tx["is_promo_item"].mean() * 100.0), 2),
    }

    with open(PROCESSED_DIR / "cleaning_log.json", "w", encoding="utf-8") as f:
        json.dump(audit_summary, f, indent=2)

    report_md = f"""# Forensic Data Cleaning & Quality Audit Report

**Generated:** {audit_summary["timestamp_utc"]}  
**Source Dataset:** Dunnhumby — *The Complete Journey* (`transaction_data.csv`, `product.csv`, `campaign_desc.csv`, `campaign_table.csv`)

## 1. Before-vs-After Data Quality Scorecard

| Data Quality Dimension | Raw Input State | Cleaned Production State | Action & Engineering Rule Applied |
| :--- | :---: | :---: | :--- |
| **Transaction Row Count** | {raw_tx_rows:,} | {len(enriched_tx):,} | Removed {exact_dups_removed + invalid_qty_removed:,} invalid/duplicate records |
| **Exact Duplicate Records** | {raw_dup_rows:,} | 0 | Exact multi-column deduplication (`drop_duplicates()`) |
| **Invalid Quantities (`<= 0`)** | {raw_zero_qty:,} | 0 | Filtered non-positive line-item quantities per retail domain rules |
| **Missing `sales_value` Nulls** | {raw_null_sales:,} | 0 | Product-level segmented median imputation + `is_imputed_sales` flag |
| **Extreme Unit-Price Outliers** | {outliers_flagged:,} | 0 uncapped | IQR fence (`Q3 + 3*IQR = ${upper_fence:.2f}`) flagging & winsorization |
| **Product Category Standardization** | Mixed case / blanks | {prod["department"].nunique()} clean depts | Trimmed whitespace, uppercased departments, mapped blanks to `UNCLASSIFIED` |

## 2. Engineered Financial & Attribution Features
- **`clean_sales_value`**: Outlier-adjusted net customer spend per line item (`${audit_summary["total_clean_net_sales"]:,.2f}` total).
- **`total_discount_cost`**: Combined absolute retail markdown + coupon discount (`${audit_summary["total_discount_burn"]:,.2f}` total).
- **`discount_depth_pct`**: Discount burn as a percentage of pre-discount gross sales value.
- **`is_targeted_campaign_tx`**: Binary attribution flag linking household purchases occurring inside assigned `[start_day, end_day]` campaign windows.
"""
    with open(REPORTS_DIR / "DATA_CLEANING_AUDIT_REPORT.md", "w", encoding="utf-8") as f:
        f.write(report_md)

    return audit_summary


if __name__ == "__main__":
    summary = run_forensic_cleaning()
    print("[SUCCESS] Stage 2 Forensic Cleaning Complete:")
    for k, v in summary.items():
        print(f"  - {k}: {v}")
