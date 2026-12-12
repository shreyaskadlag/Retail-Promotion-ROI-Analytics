# Power BI & Tableau Executive Dashboard Specification

## 1. Star Schema Data Model & Relationships
Import either the 3 pre-aggregated MySQL views (`vw_dept_weekly_promo`, `vw_campaign_lift`, `clean_transactions`) or load `data/processed/clean_transactions.csv`, `clean_products.csv`, `clean_campaign_desc.csv`, and `clean_campaign_table.csv` directly into Power BI Desktop:
- **`clean_transactions` (Fact)** $\rightarrow$ **`clean_products` (Dim)** on `product_id` (`Many-to-One`, Single direction)
- **`clean_campaign_table` (Bridge)** $\rightarrow$ **`clean_campaign_desc` (Dim)** on `campaign` (`Many-to-One`, Single direction)

## 2. Production DAX Measures (Copy-Paste into Power BI)

```dax
Total Net Revenue = SUM(clean_transactions[clean_sales_value])

Total Discount Cost = SUM(clean_transactions[total_discount_cost])

Gross Revenue Before Discount = [Total Net Revenue] + [Total Discount Cost]

Discount Burn Rate % = DIVIDE([Total Discount Cost], [Gross Revenue Before Discount], 0)

Promo Revenue Share % =
DIVIDE(
    CALCULATE([Total Net Revenue], clean_transactions[sale_type] = "Promotional"),
    [Total Net Revenue],
    0
)

Avg Basket Value =
DIVIDE(
    [Total Net Revenue],
    DISTINCTCOUNT(clean_transactions[basket_id]),
    0
)

Targeted Campaign Lift % =
VAR TargetedABV =
    CALCULATE([Avg Basket Value], clean_transactions[is_targeted_campaign_tx] = 1)
VAR ControlABV =
    CALCULATE([Avg Basket Value], clean_transactions[is_targeted_campaign_tx] = 0)
RETURN
    DIVIDE(TargetedABV - ControlABV, ControlABV, 0)
```

## 3. What-If Discount Cap Parameter
1. Ribbon: **Modeling $\rightarrow$ New Parameter $\rightarrow$ Numeric Range**
2. Name: `Discount Cap Reduction %` | Min: `0.00` | Max: `0.25` | Increment: `0.05` | Default: `0.10`
3. Measure:
```dax
Projected Margin Recovery = [Total Discount Cost] * 'Discount Cap Reduction %'[Discount Cap Reduction % Value]
```

## 4. Z-Pattern Visual Hierarchy (2-Page Layout)
- **Page 1 — Executive Promotion & Margin Overview:**
  - *Top Band (4 KPI Cards):* Total Net Revenue, Total Discount Cost, Discount Burn Rate %, Promo Revenue Share %.
  - *Middle Left (Line Chart):* Weekly Net Revenue (`week_no` vs `Total Net Revenue`, split by `sale_type`).
  - *Middle Right (Horizontal Bar Chart):* Discount Burn Rate % by `department` (highlights margin-bleeding categories).
  - *Bottom Band:* Slicers for `department`, `brand`, and `week_no`.
- **Page 2 — Campaign Attribution & What-If Simulator:**
  - *Top Left:* Clustered Column Chart comparing Targeted vs. Control Avg Basket Value across `campaign_type`.
  - *Top Right:* What-If Discount Cap Slider + Projected Margin Recovery KPI Card.
  - *Bottom:* Top Commodities Matrix (`commodity_desc`, `brand`, `Total Net Revenue`, `Total Discount Cost`, `Discount Burn Rate %`).
