"""
Stage 5: Executive-Grade Live BI Dashboard (Streamlit + Plotly)
Retail & Card-Spend Promotion ROI & Margin Lift Engine
Features custom executive KPI cards, sidebar filters, live CSV upload support,
and 4 interactive analytical tabs.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = BASE_DIR / "data" / "processed"

st.set_page_config(
    page_title="Retail Promotion ROI & Margin Lift Engine",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Executive CSS Styling
st.markdown(
    """
    <style>
    .main { background-color: #f8fafc; }
    .kpi-card {
        background: linear-gradient(135deg, #ffffff 0%, #f1f5f9 100%);
        border: 1px solid #e2e8f0;
        border-left: 5px solid #1e3a8a;
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
    }
    .kpi-title { font-size: 0.82rem; font-weight: 600; color: #475569; text-transform: uppercase; letter-spacing: 0.04em; }
    .kpi-value { font-size: 1.75rem; font-weight: 800; color: #0f172a; margin: 4px 0; }
    .kpi-delta { font-size: 0.82rem; font-weight: 600; color: #0f766e; }
    .kpi-delta-warn { font-size: 0.82rem; font-weight: 600; color: #b45309; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_default_data():
    tx = pd.read_csv(PROCESSED_DIR / "clean_transactions.csv")
    rfm = pd.read_csv(PROCESSED_DIR / "household_rfm_segments.csv")
    phases = pd.read_csv(PROCESSED_DIR / "campaign_phase_velocity.csv")
    with open(PROCESSED_DIR / "cleaning_log.json", "r", encoding="utf-8") as f:
        clean_log = json.load(f)
    with open(PROCESSED_DIR / "statistical_summary.json", "r", encoding="utf-8") as f:
        stat_summary = json.load(f)
    return tx, rfm, phases, clean_log, stat_summary


def render_kpi_card(title: str, value: str, delta_text: str, warn: bool = False):
    delta_cls = "kpi-delta-warn" if warn else "kpi-delta"
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-title">{title}</div>
            <div class="kpi-value">{value}</div>
            <div class="{delta_cls}">{delta_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main():
    tx, rfm, phases, clean_log, stat_summary = load_default_data()

    # Sidebar Controls & Live Upload Option
    st.sidebar.title("🎛️ Executive Controls")
    uploaded_file = st.sidebar.file_uploader(
        "Optional: Upload Custom Cleaned CSV",
        type=["csv"],
        help="Upload a custom transaction CSV matching the cleaned schema to dynamically refresh all KPIs.",
    )
    if uploaded_file is not None:
        tx = pd.read_csv(uploaded_file)

    all_depts = sorted(tx["department"].dropna().unique().tolist())
    selected_depts = st.sidebar.multiselect("Filter Departments", all_depts, default=all_depts)

    all_brands = sorted(tx["brand"].dropna().unique().tolist())
    selected_brands = st.sidebar.multiselect("Filter Brand Type", all_brands, default=all_brands)

    min_wk, max_wk = int(tx["week_no"].min()), int(tx["week_no"].max())
    week_range = st.sidebar.slider("Retail Week Range", min_wk, max_wk, (min_wk, max_wk))

    sale_filter = st.sidebar.radio("Sale Type View", ["All Transactions", "Promotional", "Full-Price"], index=0)

    # Apply Filters
    filtered = tx[
        (tx["department"].isin(selected_depts))
        & (tx["brand"].isin(selected_brands))
        & (tx["week_no"].between(week_range[0], week_range[1]))
    ].copy()

    if sale_filter != "All Transactions":
        filtered = filtered[filtered["sale_type"] == sale_filter]

    # Header Banner
    st.title("📊 Retail & Card-Spend Promotion ROI & Margin Lift Engine")
    st.caption(
        "End-to-End Commercial Analytics | Dunnhumby Retail Dataset | MySQL Star Schema + Python SciPy + Interactive BI"
    )

    if filtered.empty:
        st.warning("No records match the selected filter combination. Please broaden your sidebar filters.")
        return

    # Top KPI Calculations
    total_net_sales = float(filtered["clean_sales_value"].sum())
    total_discount = float(filtered["total_discount_cost"].sum())
    gross_sales = total_net_sales + total_discount
    burn_rate = (total_discount / gross_sales * 100.0) if gross_sales > 0 else 0.0
    total_baskets = int(filtered["basket_id"].nunique())
    avg_basket = total_net_sales / total_baskets if total_baskets > 0 else 0.0
    promo_share = (
        filtered.loc[filtered["sale_type"] == "Promotional", "clean_sales_value"].sum() / total_net_sales * 100.0
        if total_net_sales > 0
        else 0.0
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Net Realized Revenue", f"${total_net_sales:,.2f}", f"Across {total_baskets:,} unique baskets")
    with c2:
        render_kpi_card("Total Discount Burn", f"${total_discount:,.2f}", f"{burn_rate:.2f}% of Gross Sales", warn=burn_rate > 8.0)
    with c3:
        render_kpi_card("Promo Revenue Share", f"{promo_share:.1f}%", f"Targeted Lift: +{stat_summary['targeted_basket_lift_pct']:.2f}% ABV")
    with c4:
        render_kpi_card("Avg Basket Value (ABV)", f"${avg_basket:,.2f}", f"p-value: {stat_summary['promo_mannwhitney_p_value']:.2e}")

    st.markdown("---")

    tab1, tab2, tab3, tab4 = st.tabs([
        "1️⃣ Executive Overview",
        "2️⃣ Diagnostics & Segmentation",
        "3️⃣ Data Quality & Cleaning Audit",
        "4️⃣ What-If Simulator & Data Explorer",
    ])

    # TAB 1: Executive Overview
    with tab1:
        col_left, col_right = st.columns([1.35, 1])
        with col_left:
            weekly_df = (
                filtered.groupby(["week_no", "sale_type"], as_index=False)["clean_sales_value"]
                .sum()
                .rename(columns={"clean_sales_value": "Net Sales ($)"})
            )
            fig_trend = px.line(
                weekly_df,
                x="week_no",
                y="Net Sales ($)",
                color="sale_type",
                title="Weekly Revenue Trajectory: Promotional vs. Full-Price",
                color_discrete_map={"Promotional": "#0f766e", "Full-Price": "#1e3a8a"},
            )
            fig_trend.update_layout(height=390, margin=dict(l=20, r=20, t=45, b=20))
            st.plotly_chart(fig_trend, use_container_width=True)

        with col_right:
            dept_df = (
                filtered.groupby("department", as_index=False)
                .agg(net_sales=("clean_sales_value", "sum"), discount=("total_discount_cost", "sum"), gross=("gross_sales_value", "sum"))
            )
            dept_df["Discount Burn %"] = np.where(dept_df["gross"] > 0, (dept_df["discount"] / dept_df["gross"]) * 100.0, 0.0)
            dept_df = dept_df.sort_values("net_sales", ascending=True)
            fig_dept = px.bar(
                dept_df,
                x="net_sales",
                y="department",
                orientation="h",
                color="Discount Burn %",
                color_continuous_scale="Tealrose",
                title="Department Revenue & Discount Burn Intensity",
                labels={"net_sales": "Net Sales ($)", "department": "Department"},
            )
            fig_dept.update_layout(height=390, margin=dict(l=20, r=20, t=45, b=20))
            st.plotly_chart(fig_dept, use_container_width=True)

        # Top 10 Commodities Table
        st.subheader("🏆 Top 10 Promotional Commodities by Net Revenue")
        top_comm = (
            filtered.groupby(["department", "commodity_desc", "brand"], as_index=False)
            .agg(
                net_sales=("clean_sales_value", "sum"),
                discount_cost=("total_discount_cost", "sum"),
                units_sold=("quantity", "sum"),
            )
            .sort_values("net_sales", ascending=False)
            .head(10)
        )
        top_comm["Promo ROI Multiple"] = np.where(
            top_comm["discount_cost"] > 0,
            np.round(top_comm["net_sales"] / top_comm["discount_cost"], 2),
            0.0,
        )
        st.dataframe(top_comm, use_container_width=True, hide_index=True)

    # TAB 2: Diagnostics & Segmentation
    with tab2:
        d1, d2 = st.columns(2)
        with d1:
            seg_agg = (
                rfm.groupby("customer_segment", as_index=False)
                .agg(
                    households=("household_key", "count"),
                    avg_spend=("monetary_net_spend", "mean"),
                    avg_promo_share=("promo_item_share", "mean"),
                )
                .sort_values("avg_spend", ascending=False)
            )
            fig_seg = px.bar(
                seg_agg,
                x="customer_segment",
                y="avg_spend",
                color="customer_segment",
                text="households",
                title="Household RFM & Promo Sensitivity Segments (Avg Spend & HH Count)",
                labels={"customer_segment": "Segment", "avg_spend": "Avg Net Spend ($)"},
            )
            fig_seg.update_traces(texttemplate="%{text} HHs", textposition="outside")
            fig_seg.update_layout(showlegend=False, height=400)
            st.plotly_chart(fig_seg, use_container_width=True)

        with d2:
            if not phases.empty:
                phase_agg = phases.groupby(["campaign_type", "phase"], as_index=False)["clean_sales_value"].mean()
                fig_phase = px.bar(
                    phase_agg,
                    x="campaign_type",
                    y="clean_sales_value",
                    color="phase",
                    barmode="group",
                    title="Pre vs. During vs. Post Campaign Spend by Campaign Type",
                    labels={"campaign_type": "Campaign Type", "clean_sales_value": "Avg Household Spend ($)"},
                )
                fig_phase.update_layout(height=400)
                st.plotly_chart(fig_phase, use_container_width=True)

        # Scatter Matrix: Department Discount Depth vs Revenue
        comm_scatter = (
            filtered.groupby(["commodity_desc", "department"], as_index=False)
            .agg(
                net_sales=("clean_sales_value", "sum"),
                discount_cost=("total_discount_cost", "sum"),
                avg_disc_depth=("discount_depth_pct", "mean"),
                baskets=("basket_id", "nunique"),
            )
        )
        fig_scat = px.scatter(
            comm_scatter,
            x="avg_disc_depth",
            y="net_sales",
            size="baskets",
            color="department",
            hover_name="commodity_desc",
            title="Margin Cannibalization Quadrant: Avg Discount Depth (%) vs. Net Revenue",
            labels={"avg_disc_depth": "Avg Discount Depth (%)", "net_sales": "Net Revenue ($)"},
        )
        fig_scat.update_layout(height=420)
        st.plotly_chart(fig_scat, use_container_width=True)

    # TAB 3: Data Quality & Cleaning Audit
    with tab3:
        st.subheader("🛡️ Senior Forensic Data Cleaning & Audit Scorecard")
        q1, q2, q3, q4 = st.columns(4)
        q1.metric("Raw Rows Ingested", f"{clean_log['raw_transaction_rows']:,}")
        q2.metric("Clean Production Rows", f"{clean_log['clean_transaction_rows']:,}")
        q3.metric("Duplicates & Bad Qty Purged", f"{clean_log['exact_duplicates_removed'] + clean_log['invalid_zero_or_negative_qty_removed']:,}")
        q4.metric("Outliers Winsorized (IQR)", f"{clean_log['extreme_price_outliers_capped']:,}")

        audit_df = pd.DataFrame([
            {"Check": "Exact Multi-Column Deduplication", "Raw Issue Count": clean_log["exact_duplicates_removed"], "Resolution": "Removed exact duplicate line items"},
            {"Check": "Domain Quantity Rule (qty > 0)", "Raw Issue Count": clean_log["invalid_zero_or_negative_qty_removed"], "Resolution": "Purged zero/negative invalid quantities"},
            {"Check": "Missing Sales Value Imputation", "Raw Issue Count": clean_log["missing_sales_values_imputed"], "Resolution": "Product-level segmented median + is_imputed_sales flag"},
            {"Check": "Extreme Unit-Price Outliers", "Raw Issue Count": clean_log["extreme_price_outliers_capped"], "Resolution": f"Capped at Q3 + 3*IQR (${clean_log['iqr_upper_unit_price_fence']:.2f})"},
        ])
        st.table(audit_df)

    # TAB 4: What-If Simulator & Data Explorer
    with tab4:
        st.subheader("🎛️ Consulting What-If Simulator: Discount Cap Optimization")
        sim_col1, sim_col2 = st.columns([1, 1.4])
        with sim_col1:
            disc_cut_pct = st.slider("Simulated Discount Cap Reduction (%)", min_value=0, max_value=30, value=12, step=2)
            retention_factor = st.slider("Expected Volume Retention Rate (%)", min_value=70, max_value=100, value=94, step=2)

            projected_discount_saved = total_discount * (disc_cut_pct / 100.0)
            promo_sales_current = float(filtered.loc[filtered["sale_type"] == "Promotional", "clean_sales_value"].sum())
            simulated_volume_loss = promo_sales_current * ((100 - retention_factor) / 100.0) * (disc_cut_pct / 30.0)
            net_margin_gain = projected_discount_saved - (simulated_volume_loss * 0.25)

            st.metric("Gross Discount Burn Saved", f"${projected_discount_saved:,.2f}")
            st.metric("Estimated Net Margin Lift", f"${net_margin_gain:,.2f}", delta=f"{(net_margin_gain / max(total_net_sales, 1)) * 100:.2f}% of Net Sales")

        with sim_col2:
            st.markdown("**🔍 Filtered Transaction Explorer & One-Click Export**")
            search_term = st.text_input("Search Commodity or Department", "")
            explorer_df = filtered[
                [
                    "household_key", "basket_id", "week_no", "department",
                    "commodity_desc", "brand", "quantity", "clean_sales_value",
                    "total_discount_cost", "sale_type"
                ]
            ].copy()
            if search_term:
                mask = (
                    explorer_df["commodity_desc"].str.contains(search_term, case=False, na=False)
                    | explorer_df["department"].str.contains(search_term, case=False, na=False)
                )
                explorer_df = explorer_df[mask]

            st.dataframe(explorer_df.head(250), use_container_width=True, hide_index=True)
            csv_bytes = explorer_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="⬇️ Download Filtered Dataset (CSV)",
                data=csv_bytes,
                file_name="filtered_promo_roi_export.csv",
                mime="text/csv",
            )


if __name__ == "__main__":
    main()
