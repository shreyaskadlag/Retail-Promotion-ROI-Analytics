"""
Official Kaggle API Downloader & Dataset Integrity Verifier
Dataset: Dunnhumby - The Complete Journey (frtgnn/dunnhumby-the-complete-journey)
"""
import os
import sys
import zipfile
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
DATASET_SLUG = "frtgnn/dunnhumby-the-complete-journey"
REQUIRED_FILES = [
    "transaction_data.csv",
    "product.csv",
    "campaign_desc.csv",
    "campaign_table.csv",
]


def verify_raw_files(raw_dir: Path = RAW_DIR) -> dict:
    """Checks whether all 4 required Dunnhumby CSV files exist and are non-empty."""
    status = {}
    for fname in REQUIRED_FILES:
        fpath = raw_dir / fname
        if fpath.exists() and fpath.stat().st_size > 0:
            status[fname] = {"exists": True, "size_mb": round(fpath.stat().st_size / (1024 * 1024), 3)}
        else:
            status[fname] = {"exists": False, "size_mb": 0.0}
    return status


def download_from_kaggle() -> None:
    """Downloads and extracts the Dunnhumby dataset using the official Kaggle API."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError:
        print("[ERROR] 'kaggle' package not installed. Run: pip install kaggle")
        sys.exit(1)

    api = KaggleApi()
    try:
        api.authenticate()
    except Exception as exc:
        print("[ERROR] Kaggle credentials not found.")
        print("Place kaggle.json in ~/.kaggle/kaggle.json (or C:\\Users\\<You>\\.kaggle\\kaggle.json)")
        print("OR manually download from: https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey")
        print(f"Details: {exc}")
        sys.exit(1)

    print(f"[INFO] Downloading {DATASET_SLUG} into {RAW_DIR} ...")
    api.dataset_download_files(DATASET_SLUG, path=str(RAW_DIR), unzip=True)
    print("[SUCCESS] Download & extraction complete.")


if __name__ == "__main__":
    current = verify_raw_files()
    missing = [k for k, v in current.items() if not v["exists"]]
    if not missing:
        print("[OK] All 4 Dunnhumby CSV files are present in data/raw/:")
        for k, v in current.items():
            print(f"  - {k}: {v['size_mb']} MB")
    else:
        print(f"[INFO] Missing files: {missing}. Attempting Kaggle API download...")
        download_from_kaggle()
