# Boomerang | Phase 1 review

**Decision requested — review the purchase definition and observation boundaries before preparation.** Household histories support a chronological study. Campaign data support descriptive analysis with substantial limits on attribution. No churn label, intervention effect or profit estimate has been calculated.

## Source and reconciliation

Six contiguous parts aa–af yielded 188,047,722 bytes. All 16 ZIP members passed CRC verification before extraction. SHA-256 for the supplied archive is `8def7216cb77b52fc0b013d4673cd1c890fc405594177bd833989d37f6dc0a86`. This identifies the supplied copy. No independent publisher checksum was available.

Each CSV matched its Parquet counterpart in row count. This check does not establish cell-level identity. The [executed notebook](notebooks/01_Data_Audit.ipynb) contains the inventory, CSV hashes, inferred schemas and aggregate tables. The CSVs supplied all primary measures.

| Preliminary measure | Reported | Observed |
|---|---:|---:|
| Distinct transaction households | 2,500 | 2,500 |
| Transaction lines | 2,595,732 | 2,595,732 |
| Distinct basket IDs | 276,484 | 276,484 |
| Days | 711 | 711 distinct, days 1–711 inclusive |
| Product records | 92,353 | 92,353 |
| Campaign IDs | 30 | 30 |
| Household assignments | 7,208 | 7,208 |
| Redemptions | 2,318 | 2,318 |

## Data quality and linkage

No parsed nulls or incomplete candidate keys were found. Space-only fields occur in 15 product records per department, commodity and subcommodity field, and in 30,607 product sizes. Commodity counts below retain the source codes, including blanks. The demographic table covers only 801 households (32.04%). Requiring a profile would lose 1,168,429 transaction lines. Several demographic columns use opaque classification labels. Avoid guessing their meanings.

- Basket–product is unique. Every basket maps to one household, day and store. Every transaction product exists in the catalogue. All parsed transaction times pass the numeric HHMM range check.
- All assignment households and campaign IDs resolve. Every redemption matches an assignment, a campaign–coupon pair and a shopping day. None falls outside its campaign. However, 315 of 2,318 (13.6%) lack an eligible product on that household-day. Even the 2,003 compatible events cannot uniquely establish a discounted line.
- The 124,548 offer rows include 5,164 exact excess copies at campaign–coupon–product grain. All offer products resolve. No other table has exact duplicate rows.
- The 36,786,524 promotion records have 15,245 excess rows at store–product–week grain with differing merchandising fields. Direct joins risk multiplying sales. Products and stores resolve, but only 115 of 582 stores and weeks 9–101 are represented. Of all sales lines, 2,031,958 (78.3%) lack a matching key. Missing records cannot establish absence of promotion.
- Campaigns start as early as day 224. One ends on day 719, eight days beyond purchase coverage. Late campaigns lack complete follow-up.

## Transactions and accounting

No negative quantities or sales occurred. Of 14,466 zero-unit lines, 67 have positive sales. There are 18,850 zero-sales lines, including 4,998 with a coupon adjustment and 3,773 with a retail adjustment (possibly overlapping). There are 942 zero-total baskets. Of 23,136 quantities above 100, 20,267 are KIOSK-GAS, 2,868 MISC SALES TRAN and one PRODUCE. The maximum is 89,638. Mixed units make a universal quantity cutoff risky. The 99.9th percentile of line sales is 45.47 and the maximum is 840.

| Field | Negative rows | Positive rows | Signed sum |
|---|---:|---:|---:|
| Retail | 1,303,026 | 36 | −1,398,334.84 |
| Coupon | 36,422 | 0 | −42,611.54 |
| Coupon match | 17,449 | 0 | −7,575.81 |

Every match adjustment accompanies a coupon. Retail and coupon adjustments coincide on 20,049 lines. Subtracting all three signed fields from recorded sales of 8,057,463.08 implies 9,505,985.27 before discounts **if** sales are net of three separate adjustments. This yields 17 negative implied line bases. Check reimbursement, sign reversals and the definition of sales before using this identity. Neither total establishes customer outlay, profit or incremental lift. Transaction coupons cannot automatically be classified as personalised campaign redemptions.

## Observation and feasibility

![Active households and available history](coverage.png)

Active households rise from 482 in the first 28 days to 2,011 in block four. The final block has only 11 days. Median first purchase is day 69. Median household span is 627 days with 79 baskets and 70 shopping days. Three households shop on one day only. Across 223,033 completed between-day gaps, the median is 3 days, the 90th percentile 14 and the 99th 61. Frequent shoppers contribute more intervals. The median final gap is 6 days and the 90th percentile 62. Final gaps are censored. A temporary absence can exceed a month even among returning shoppers.

| Question | Observed support | Assessment |
|---|---|---|
| A · Partial churn | 153,088 of 286,548 household–commodity pairs have three or more positive-quantity days. Of those repeated pairs, 94,253 show shopping at least 28 days after their last commodity visit and 71,880 at least 56 days later. | Promising for within-store disengagement. Vary windows and account for cadence and seasonality. Neither threshold proves churn or switching. |
| B · Replenishment | 188,339 of 1,395,171 household–product pairs (13.5%) yield two or more completed gaps, spanning 2,398 households. Commodity support is 53.4%. | Product timing evidence is sparse despite broad household reach. Review category fallback and future-window validation. Two gaps alone cannot establish a stable cycle. |
| C · Incentive dependency | 1,584 households assigned, 1,316 across multiple campaigns. Only 434 redeem, 210 in multiple campaigns and 193 of those shop at least 28 days after their last redemption. | Descriptive study feasible on a selected subset. Later shopping is not evidence of recovery caused by a coupon. Targeting, redemption selection and limited follow-up prevent direct comparison of tapering policies. |
| D · Uncertainty | 2,198 households have at least 20 shopping days, 1,567 have 50 and 852 have 100. These are full-panel upper bounds for earlier cutoffs. | Plan household-level resampling, time-separated calibration and abstention for sparse histories. Reliability and intervention uncertainty remain unevaluated. |

## Decisions for review

1. Compare all recorded visits with positive-spend grocery visits. Decide how to treat fuel, miscellaneous lines, free items and zero-total baskets separately for visits and spend.
2. Confirm discount definitions against a source guide. Review duplicate offer mappings, multi-code promotion aggregation and unlinked redemption handling before joining.
3. Review delayed entry and full follow-up requirements. Compare fixed and household-specific inactivity later using historical information available at each cutoff. Leave regularity and horizon thresholds open.
4. Keep demographic coverage optional. Treat campaign recovery as observational and any future margin or response scenarios as assumptions.

No source rows were altered. Phase 2 awaits approval.
