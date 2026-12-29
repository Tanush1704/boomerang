# Phase 2 | Preparation review

[Executed notebook](notebooks/02_Data_Preparation.ipynb) · [Field definitions and keys](DATA_DICTIONARY.md) · [Decision log with counts](PREPARATION_DECISIONS.md)

The workflow reads the eight CSV members in the verified original ZIP. It checks CRCs before extraction and compares archive hashes before and after processing. It uses disk-backed DuckDB with two threads, a 1 GB buffer budget and weekly partitioning for promotions. The 13 generated Parquet files and manifest are local, ignored products. The raw release SHA-256 is `8def7216cb77b52fc0b013d4673cd1c890fc405594177bd833989d37f6dc0a86`.

## Verified build

All five code cells ran in a fresh Python 3.12 Jupyter kernel. The hardened suite passed all nine tests, including five release integration tests. No tests skipped. Colab instructions use runtime-relative paths. Hosted Colab itself was not exercised.

| Table | Input rows or distinct entities | Prepared rows |
|---|---:|---:|
| lines | 2,595,732 | 2,595,732 |
| baskets | 276,484 IDs | 276,484 |
| shopping_days | 2,595,732 lines | 225,533 |
| coverage | 2,500 households | 2,500 |
| category_days | 2,595,732 lines | 1,894,406 |
| product_days | 2,595,732 lines | 2,587,805 |
| products | 92,353 | 92,353 |
| demographics | 801 | 801 |
| campaigns | 30 | 30 |
| assignments | 7,208 | 7,208 |
| coupon_products | 124,548 | 119,384 |
| redemptions | 2,318 | 2,318 |
| promotions | 36,786,524 | 36,771,279 |

The 13 output keys are unique. Row-level comparisons against source preserved transaction identifiers, households, dates, stores, times, weeks, quantities and all four raw financial values. Each export was read back for row counts. The product join and subsequent optional demographic and weekly promotion joins maintained 2,595,732 lines and 276,484 baskets. Each activity rollup reconciled to all underlying lines and the signed totals below. Shopping-day basket counts also sum to 276,484.

| Control | Before and after |
|---|---:|
| Quantity checksum across different units | 260,685,622 |
| Recorded sales | 8,057,463.08 |
| Retail adjustments | −1,398,334.84 |
| Coupon adjustments | −42,611.54 |
| Coupon matching | −7,575.81 |

Of 36,771,279 promotion keys, 36,756,034 have one row. The remaining 15,245 have two rows each. Display alone varies on 15,140 keys, mailer alone on 37 and both on 68. Using original rows directly would add 858 line matches. Aggregating paired codes preserves variants without inflation. The 2,031,958 lines without matched promotions remain intact.

See the decision log for the zero-value and unmatched redemption breakdowns. All assigned campaign IDs and all redemption household–campaign keys resolve. The evidence supports candidate links only.

## Financial evidence

The [Dunnhumby source page](https://www.dunnhumby.com/source-files/) returned HTTP 403 from this environment. The ZIP contains data files only. **Original accounting definitions remain unverified.** The [completejourney package reference](https://github.com/cran/completejourney/blob/master/man/transactions_sample.Rd) and [companion vignette](https://github.com/cran/completejourney/blob/master/vignettes/completejourney.Rmd) describe a related 84.51° release covering 53 weeks and 1,469,307 lines. Its definitions provide hypotheses for this 102-week dataset.

| Field | Related release interpretation | What remains unresolved |
|---|---|---|
| SALES_VALUE | Amount received by retailer | Manufacturer reimbursement and customer cash paid in this release |
| RETAIL_DISC | Loyalty pricing adjustment | Exact funding and positive adjustments |
| COUPON_DISC | Manufacturer coupon | Reimbursement, funding and linkage to individual campaigns |
| COUPON_MATCH_DISC | Retailer matching a manufacturer coupon | Whether already included in sales and which amounts are reimbursed |

If the retailer receives reimbursement, customer payment can differ from sales. If instead all adjustments are separate reductions from a gross amount, a different reconstruction applies. The Phase 1 implied base is only a diagnostic. No reconstructed payment, profit, gross price, retailer cost or causal uplift appears in the outputs. Only source signs, cent arithmetic and reconciliation are verified.

## Review before further analysis

1. Keep the department proxy or review commodity-level grocery scope, especially nutrition, mixed general merchandise and services.
2. Choose visit evidence for each question. A possible free item may inform replenishment while contributing no recorded sales. Zero-unit events need separate review.
3. Obtain the original codebook before adopting any customer-spend or subsidy identity. Keep unlinked redemptions separate from line attribution.
4. Use historical activity tables for category and product timing. Campaign assignments and redemptions support observational comparisons only. Missing merchandising coverage is unknown. Preserve short histories for uncertainty assessment and handle late entry and incomplete follow-up explicitly. Do not use retrospective audit flags as predictors.

No customer eligibility rule, churn definition, prediction horizon, model or action policy was implemented.
