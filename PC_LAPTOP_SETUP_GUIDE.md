# Beginner-Friendly Windows PC & Laptop Setup Guide

Follow this step-by-step guide to extract, run, and view your live interactive dashboard on your Windows laptop or PC. Zero prior DevOps knowledge is required!

---

## Step 1: Check Prerequisites (Takes 1 Minute)
1. **Python 3.10 or higher:**
   - Open **Command Prompt (CMD)** or **PowerShell** and type:
     ```powershell
     python --version
     ```
   - If you see `Python 3.10.x`, `3.11.x`, or `3.12.x`, you are ready!
   - If not installed, download Python from [python.org/downloads](https://www.python.org/downloads/) and **make sure you check the box `"Add python.exe to PATH"`** during installation.
2. **VS Code (Recommended):** Open the extracted `retail-promo-roi-analytics` folder inside Visual Studio Code (`File -> Open Folder`).

---

## Step 2: Easiest Option — One-Click Windows Launcher
1. Extract `retail-promo-roi-analytics.zip` to a clean folder such as `C:\Projects\retail-promo-roi-analytics\`.
2. Double-click **`run_project.bat`**.
3. Wait ~60 seconds on the first run while it creates `.venv`, installs packages, cleans the dataset, and opens your browser automatically at **`http://localhost:8501`**.

---

## Step 3: Manual Terminal Setup (VS Code PowerShell / CMD)
If you prefer running commands yourself inside VS Code (`Ctrl + ~` to open Terminal):

```powershell
# 1. Create a virtual environment
python -m venv .venv

# 2. If PowerShell blocks script activation, run this line once:
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 3. Activate the virtual environment
.venv\Scripts\activate

# 4. Install required Python libraries
pip install -r requirements.txt

# 5. Run the forensic cleaning & statistical modeling scripts
python src/ingest_and_clean.py
python src/analysis_and_modeling.py

# 6. Launch the interactive live dashboard
streamlit run src/app.py
```

---

## Step 4: Optional — Upgrade to Full 2.59M-Row Kaggle Dataset
This ZIP already includes a ready-to-run 25,085-row Dunnhumby-schema dataset so everything launches immediately offline. To run on all **2.59 million rows**:
1. Download `archive.zip` from [Kaggle: Dunnhumby - The Complete Journey](https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey).
2. Extract `transaction_data.csv`, `product.csv`, `campaign_desc.csv`, and `campaign_table.csv` into `data/raw/` (overwriting the sample CSVs).
3. Re-run `python src/ingest_and_clean.py` and `python src/analysis_and_modeling.py`.

---

## Troubleshooting Quick-Fix Table

| Error / Issue | Exact Fix |
| :--- | :--- |
| `'python' is not recognized` | Reinstall Python and check **"Add Python to PATH"**, or try `py -m venv .venv`. |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in PowerShell before activating `.venv`. |
| `Port 8501 is already in use` | Run `streamlit run src/app.py --server.port 8502` and open `http://localhost:8502`. |
| `ModuleNotFoundError: No module named 'streamlit'` | Make sure `(.venv)` appears at the left of your terminal prompt, then run `pip install -r requirements.txt`. |
