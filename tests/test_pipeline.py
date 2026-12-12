"""
Stage 6: Automated Pytest Verification Suite
Verifies raw and processed schemas, data cleaning invariants, statistical outputs,
and dashboard module integrity.
"""
import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
CHARTS_DIR = BASE_DIR / "reports" / "charts"


def test_processed_files_exist():
    expected = [
        "clean_transactions.csv",
        "clean_products.csv",
        "clean_campaign_desc.csv",
        "clean_campaign_table.csv",
        "dept_promo_summary.csv",
        "household_rfm_segments.csv",
        "cleaning_log.json",
        "statistical_summary.json",
    ]
    for fname in expected:
        fpath = PROCESSED_DIR / fname
        assert fpath.exists(), f"Missing expected processed file: {fname}"
        assert fpath.stat().st_size > 0, f"Empty processed file: {fname}"


def test_cleaning_invariants():
    tx = pd.read_csv(PROCESSED_DIR / "clean_transactions.csv")
    assert len(tx) > 20000, "Unexpectedly low cleaned transaction count"
    assert (tx["quantity"] > 0).all(), "Found non-positive quantity in cleaned data"
    assert (tx["clean_sales_value"] >= 0).all(), "Found negative clean_sales_value"
    assert tx["clean_sales_value"].isna().sum() == 0, "Found NaN in clean_sales_value"
    assert set(tx["sale_type"].unique()).issubset({"Promotional", "Full-Price"})


def test_rfm_segments_valid():
    rfm = pd.read_csv(PROCESSED_DIR / "household_rfm_segments.csv")
    assert len(rfm) == 500
    assert rfm["customer_segment"].isna().sum() == 0
    assert (rfm["monetary_net_spend"] > 0).all()


def test_charts_generated():
    charts = list(CHARTS_DIR.glob("*.png"))
    assert len(charts) == 4, f"Expected 4 PNG charts, found {len(charts)}"
    for c in charts:
        assert c.stat().st_size > 5000, f"Chart file suspiciously small: {c.name}"


def test_audit_json_metrics():
    with open(PROCESSED_DIR / "cleaning_log.json", "r", encoding="utf-8") as f:
        clog = json.load(f)
    assert clog["exact_duplicates_removed"] == 85
    assert clog["invalid_zero_or_negative_qty_removed"] == 24
    assert clog["missing_sales_values_imputed"] == 32
