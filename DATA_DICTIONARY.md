# Phase 2 data dictionary

Each name below is a Zstandard-compressed Parquet file under `data/processed/`. The accompanying `manifest.json` records the input SHA-256, row counts, keys, exact DuckDB types and diagnostics. Column names from CSV retain source case. DuckDB resolves names case-insensitively. Day and week are study indices. No calendar dates or customer enrolment dates are inferred.

| Table | Unique key | Contents and use |
|---|---|---|
| lines | BASKET_ID, PRODUCT_ID | Household, DAY, STORE_ID, WEEK_NO, TRANS_TIME as recorded, QUANTITY, financial fields, department, commodity and flags below |
| products | PRODUCT_ID | Manufacturer, department, brand, commodity, subcommodity and size text. Use a left join |
| demographics | household_key | Original classification codes, homeowner and child descriptors. Optional left join only |
| baskets | BASKET_ID | Household, day, store, week and activity totals |
| shopping_days | household_key, DAY | Distinct basket_count and activity totals across stores |
| product_days | household_key, DAY, PRODUCT_ID | Activity totals for a product across baskets |
| category_days | household_key, DAY, DEPARTMENT, COMMODITY_DESC | Activity totals across products. Null labels form explicit unknown groups. Use null-safe equality |
| coverage | household_key | first_observed and last_observed activity days, shopping_dates count, panel_start and panel_end inclusive, first_grocery and last_grocery flagged days, possibly null |
| campaigns | CAMPAIGN | DESCRIPTION type and original START_DAY and END_DAY |
| assignments | CAMPAIGN, household_key | Assigned type DESCRIPTION. Does not establish contact, use or effect |
| coupon_products | CAMPAIGN, COUPON_UPC, PRODUCT_ID | Eligibility mapping with source_rows multiplicity. A coupon may cover many products |
| redemptions | household_key, DAY, CAMPAIGN, COUPON_UPC | One observed redemption. eligible_count counts same-day eligible transaction lines and discounted_count counts those with a nonzero coupon adjustment. has_trip means any transaction that day. any_coupon includes unrelated coupon adjustments that day. ever_eligible means an eligible item occurs anywhere in household history |
| promotions | WEEK_NO, STORE_ID, PRODUCT_ID | records counts source rows. pairs holds sorted comma-separated display:mailer code pairs, including repeats. displays and mailers count distinct codes, including 0. A missing key means unknown coverage |

## Line and aggregate measures

- The four raw_ fields preserve parsed source amounts. SALES_VALUE, RETAIL_DISC, COUPON_DISC and COUPON_MATCH_DISC are corresponding signed amounts at two decimals. No funding or net price is derived. QUANTITY keeps source units. Summed units are reconciliation controls across heterogeneous units.
- activity is the department-based class in the decision log. review_limit is the discrete 99.9th percentile of positive quantities within department, null without any. review_quantity flags a strict exceedance. It never excludes a row.
- zero_units and zero_sales test equality to zero. possible_free requires positive units, zero cent sales and at least one negative adjustment. positive_retail flags a positive cent retail adjustment. has_retail, has_coupon and has_match indicate nonzero cent adjustments of the corresponding types.
- Each of the four activity rollups includes line_count, signed amount and quantity sums, positive_unit_lines, paid_unit_lines (both quantity and sales positive), each Boolean flag summed as a count with suffix _lines, and grocery, fuel, misc and ambiguous counts and sales with suffixes _lines and _sales. Mixed visits contribute to multiple classes. Count distinct visit keys for visits. A recorded positive sale does not establish actual cash paid.
- Use line records to apply combined conditions such as positive grocery units with positive sales. Independent aggregate counts do not establish intersection. Do not sum distinct basket counts across categories. Do not attach many-to-many eligibility or redemptions directly to sales.
- All full-panel limits, ever_eligible and coverage boundaries are descriptive audit information. For future as-of analysis recompute historical quantities from records available by the cutoff and require observable follow-up. The last observed day is neither a churn event nor proof of withdrawal.
