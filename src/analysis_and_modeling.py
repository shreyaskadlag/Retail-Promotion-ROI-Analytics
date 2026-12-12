"""
Stage 4: Statistical Analysis, RFM Household Segmentation & Chart Generation
Runs Mann-Whitney U basket lift hypothesis testing, campaign pre/during/post
spend velocity analysis, RFM household segmentation, and exports publication-ready
PNG charts to reports/charts/ + processed analytical tables.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"
CHARTS_DIR = BASE_DIR / "reports" / "charts"


def run_analysis_and_charts() -> dict:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="deep")

    tx = pd.read_csv(PROCESSED_DIR / "clean_transactions.csv")
    camp_desc = pd.read_csv(PROCESSED_DIR / "clean_campaign_desc.csv")
    camp_table = pd.read_csv(PROCESSED_DIR / "clean_campaign_table.csv")

    # 1. Basket-Level Statistical Hypothesis Test (Promo vs. Full-Price Basket Spend)
    baskets = tx.groupby(["basket_id", "household_key", "day", "week_no"], as_index=False).agg(
        basket_net_spend=("clean_sales_value", "sum"),
        basket_discount=("total_discount_cost", "sum"),
        basket_units=("quantity", "sum"),
        is_targeted=("is_targeted_campaign_tx", "max"),
    )
    baskets["is_promo_basket"] = (baskets["basket_discount"] > 0).astype(int)

    promo_baskets = baskets.loc[baskets["is_promo_basket"] == 1, "basket_net_spend"]
    full_baskets = baskets.loc[baskets["is_promo_basket"] == 0, "basket_net_spend"]

    u_stat, p_val_promo = stats.mannwhitneyu(promo_baskets, full_baskets, alternative="two-sided")
    promo_lift_pct = ((promo_baskets.mean() - full_baskets.mean()) / full_baskets.mean()) * 100.0

    # Targeted vs. Control Basket Lift
    targ_baskets = baskets.loc[baskets["is_targeted"] == 1, "basket_net_spend"]
    ctrl_baskets = baskets.loc[baskets["is_targeted"] == 0, "basket_net_spend"]
    _, p_val_targeted = stats.mannwhitneyu(targ_baskets, ctrl_baskets, alternative="two-sided")
    targeted_lift_pct = ((targ_baskets.mean() - ctrl_baskets.mean()) / ctrl_baskets.mean()) * 100.0

    # 2. Department Performance & Discount Burn Summary
    dept_summary = (
        tx.groupby("department", as_index=False)
        .agg(
            baskets=("basket_id", "nunique"),
            units=("quantity", "sum"),
            net_sales=("clean_sales_value", "sum"),
            discount_cost=("total_discount_cost", "sum"),
            gross_sales=("gross_sales_value", "sum"),
        )
        .sort_values("net_sales", ascending=False)
    )
    dept_summary["discount_burn_pct"] = np.round(
        (dept_summary["discount_cost"] / dept_summary["gross_sales"].replace(0, np.nan)) * 100.0, 2
    ).fillna(0.0)
    dept_summary["promo_roi_ratio"] = np.round(
        dept_summary["net_sales"] / dept_summary["discount_cost"].replace(0, np.nan), 2
    ).fillna(0.0)
    dept_summary.to_csv(PROCESSED_DIR / "dept_promo_summary.csv", index=False)

    # 3. Household RFM + Promo Sensitivity Segmentation
    max_day = int(tx["day"].max())
    rfm = tx.groupby("household_key", as_index=False).agg(
        recency_days=("day", lambda s: max_day - int(s.max())),
        frequency_baskets=("basket_id", "nunique"),
        monetary_net_spend=("clean_sales_value", "sum"),
        total_discount_taken=("total_discount_cost", "sum"),
        promo_item_share=("is_promo_item", "mean"),
    )
    rfm["r_score"] = pd.qcut(rfm["recency_days"].rank(method="first"), 4, labels=[4, 3, 2, 1]).astype(int)
    rfm["f_score"] = pd.qcut(rfm["frequency_baskets"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["m_score"] = pd.qcut(rfm["monetary_net_spend"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["rfm_total"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]

    def classify_segment(row):
        if row["rfm_total"] >= 10 and row["promo_item_share"] < 0.45:
            return "Full-Price Champions"
        if row["rfm_total"] >= 9:
            return "Promo-Responsive Loyalists"
        if row["promo_item_share"] >= 0.50:
            return "Cherry-Picking Deal Hunters"
        if row["r_score"] <= 2:
            return "At-Risk / Lapsing"
        return "Steady Mid-Tier"

    rfm["customer_segment"] = rfm.apply(classify_segment, axis=1)
    rfm.to_csv(PROCESSED_DIR / "household_rfm_segments.csv", index=False)

    # 4. Campaign Pre / During / Post Spend Velocity Table
    phase_records = []
    for row in camp_desc.itertuples(index=False):
        c_id = int(row.campaign)
        s_day = int(row.start_day)
        e_day = int(row.end_day)
        c_type = str(row.description)
        targeted_hhs = set(camp_table.loc[camp_table["campaign"] == c_id, "household_key"].astype(int))
        sub = tx[(tx["day"] >= s_day - 30) & (tx["day"] <= e_day + 30) & (tx["household_key"].isin(targeted_hhs))].copy()
        if sub.empty:
            continue
        sub["phase"] = np.where(
            sub["day"] < s_day,
            "1. Pre-Campaign (-30d)",
            np.where(sub["day"] <= e_day, "2. During Campaign", "3. Post-Campaign (+30d)"),
        )
        grp = sub.groupby(["phase", "household_key"], as_index=False)["clean_sales_value"].sum()
        phase_avg = grp.groupby("phase", as_index=False)["clean_sales_value"].mean()
        phase_avg["campaign"] = c_id
        phase_avg["campaign_type"] = c_type
        phase_records.append(phase_avg)

    df_phases = pd.concat(phase_records, ignore_index=True) if phase_records else pd.DataFrame()
    df_phases.to_csv(PROCESSED_DIR / "campaign_phase_velocity.csv", index=False)

    # 5. Export High-Resolution Static Charts for README & Stakeholder Report
    # Chart 1: Department Net Sales vs. Discount Burn Rate
    fig, ax1 = plt.subplots(figsize=(10, 5.2))
    top_depts = dept_summary.head(8)
    bars = ax1.bar(top_depts["department"], top_depts["net_sales"], color="#1f4e78", alpha=0.88, label="Net Sales ($)")
    ax1.set_ylabel("Net Sales ($)", color="#1f4e78", fontweight="bold")
    ax1.tick_params(axis="x", rotation=25)
    ax2 = ax1.twinx()
    ax2.plot(top_depts["department"], top_depts["discount_burn_pct"], color="#d95f02", marker="o", linewidth=2.5, label="Discount Burn %")
    ax2.set_ylabel("Discount Burn Rate (%)", color="#d95f02", fontweight="bold")
    ax2.grid(False)
    plt.title("Department Net Sales vs. Promotional Discount Burn Rate", fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "01_dept_sales_vs_discount_burn.png", dpi=160)
    plt.close(fig)

    # Chart 2: Weekly Promotional vs. Full-Price Revenue Trend
    weekly = tx.groupby(["week_no", "sale_type"], as_index=False)["clean_sales_value"].sum()
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for stype, color in [("Promotional", "#0f766e"), ("Full-Price", "#334155")]:
        sub = weekly[weekly["sale_type"] == stype]
        ax.plot(sub["week_no"], sub["clean_sales_value"], label=stype, color=color, linewidth=2.0)
    ax.set_title("Weekly Revenue Trajectory: Promotional vs. Full-Price Sales", fontsize=13, fontweight="bold")
    ax.set_xlabel("Retail Week Number")
    ax.set_ylabel("Net Sales ($)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "02_weekly_promo_vs_fullprice_trend.png", dpi=160)
    plt.close(fig)

    # Chart 3: Household RFM + Promo Sensitivity Segments
    seg_summary = (
        rfm.groupby("customer_segment", as_index=False)
        .agg(households=("household_key", "count"), avg_spend=("monetary_net_spend", "mean"))
        .sort_values("avg_spend", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.barh(seg_summary["customer_segment"], seg_summary["avg_spend"], color="#2563eb", alpha=0.9)
    for idx, r in enumerate(seg_summary.itertuples(index=False)):
        ax.text(r.avg_spend + 8, idx, f"${r.avg_spend:,.0f} ({r.households} HHs)", va="center", fontsize=9.5)
    ax.set_xlim(0, seg_summary["avg_spend"].max() * 1.28)
    ax.set_title("Average Household Spend by RFM & Promotion Sensitivity Segment", fontsize=13, fontweight="bold")
    ax.set_xlabel("Average Net Spend per Household ($)")
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "03_rfm_promo_segments.png", dpi=160)
    plt.close(fig)

    # Chart 4: Campaign Pre / During / Post Average Household Spend
    if not df_phases.empty:
        phase_overall = df_phases.groupby("phase", as_index=False)["clean_sales_value"].mean()
        fig, ax = plt.subplots(figsize=(8.5, 4.6))
        colors = ["#64748b", "#16a34a", "#0284c7"]
        ax.bar(phase_overall["phase"], phase_overall["clean_sales_value"], color=colors[: len(phase_overall)], width=0.52)
        for idx, r in enumerate(phase_overall.itertuples(index=False)):
            ax.text(idx, r.clean_sales_value + 1.5, f"${r.clean_sales_value:,.2f}", ha="center", fontweight="bold")
        ax.set_ylim(0, phase_overall["clean_sales_value"].max() * 1.22)
        ax.set_title("Targeted Household Spend Velocity: Pre vs. During vs. Post Campaign", fontsize=12.5, fontweight="bold")
        ax.set_ylabel("Avg Spend per Targeted Household ($)")
        fig.tight_layout()
        fig.savefig(CHARTS_DIR / "04_campaign_spend_velocity.png", dpi=160)
        plt.close(fig)

    metrics = {
        "total_baskets": int(len(baskets)),
        "avg_promo_basket": round(float(promo_baskets.mean()), 2),
        "avg_full_price_basket": round(float(full_baskets.mean()), 2),
        "promo_basket_lift_pct": round(float(promo_lift_pct), 2),
        "promo_mannwhitney_p_value": float(p_val_promo),
        "avg_targeted_basket": round(float(targ_baskets.mean()), 2),
        "avg_control_basket": round(float(ctrl_baskets.mean()), 2),
        "targeted_basket_lift_pct": round(float(targeted_lift_pct), 2),
        "targeted_mannwhitney_p_value": float(p_val_targeted),
        "top_revenue_department": str(dept_summary.iloc[0]["department"]),
        "highest_burn_department": str(dept_summary.sort_values("discount_burn_pct", ascending=False).iloc[0]["department"]),
        "highest_burn_pct": float(dept_summary["discount_burn_pct"].max()),
        "total_households_segmented": int(len(rfm)),
    }

    with open(PROCESSED_DIR / "statistical_summary.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


if __name__ == "__main__":
    res = run_analysis_and_charts()
    print("[SUCCESS] Stage 4 Statistical Modeling & Chart Export Complete:")
    for k, v in res.items():
        print(f"  - {k}: {v}")
