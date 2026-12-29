# Phase 3 · Which absences deserve attention?

**Recommendation for review.** Compare four versus eight grocery shopping days in 112 days, with an optional spread requirement. Keep 28, 42 and 56 days as fixed lapse benchmarks and compare a floor-constrained personal rule. Even the 90-day rule frequently precedes a return. No threshold here establishes permanent departure or justifies an automatic coupon.

[Executed notebook with figures and full tables](notebooks/03_Exploratory_Data_Analysis.ipynb) · [Analysis code](eda.py) · [Boundary tests](test_eda.py)

## Evidence boundary

The analysis verifies the original ZIP hash and the grains and row counts of all 13 prepared files. It uses study days 1–560, exactly 20 four-week blocks. Days 561–711 are reserved for later evaluation. Prior release audits described the full panel, so the reservation is analytical and cannot confer complete blindness. The release metadata checks use the whole archive. No post-560 shopping outcomes enter Phase 3 statistics. The last 151 days will not support every possible future horizon.

A visit is a household-day with at least one positive-unit grocery line. Spending sums recorded sales for those qualifying lines, and basket size counts product lines. Classifications are provisional. Household identifiers are not people. The first record may reflect entry into observation, while the end of follow-up censors unresolved gaps. Missing trips may have occurred elsewhere. Currency amounts cannot establish customer payment, funding or profit.

## Scope changes the clock

| Definition | Homes | Shopping days | Completed gap P50 / P90 | Gaps over 28 days |
|---|---:|---:|---:|---:|
| All records | 2,498 | 173,261 | 3 / 14 | 3.37% |
| Store positive units | 2,498 | 173,113 | 3 / 14 | 3.37% |
| Grocery positive units | 2,497 | 154,339 | 4 / 15 | 3.97% |
| Grocery positive sales | 2,497 | 154,338 | 4 / 15 | 3.97% |
| Grocery both positive | 2,497 | 154,337 | 4 / 15 | 3.97% |
| Expanded grocery units | 2,497 | 156,698 | 4 / 15 | 3.88% |

Positive sales add one household-day and lose two relative to grocery units. Keep the latter as a behavioural reference and the joint condition for sensitivity. Of 754 zero-total baskets, 305 contain positive units and 13 contain a possible free item. Across all baskets 2,300 grocery lines qualify as possibly free. Discounts and zero prices do not prove giveaways.

The larger decision is scope. Grocery accounts for 1,698,733 lines, fuel 16,784, miscellaneous 6,964 and ambiguous departments 253,443. Fuel alone reaches 1,253 households. Keep fuel and miscellaneous evidence separate. DRUG GM combines candy, baby foods, tobacco and household goods. Adding only two candy classes and baby foods produces 2,359 extra shopping days. Review a commodity-level whitelist before changing the department proxy. Do not automatically reset a grocery lapse on a fuel stop.

## How heterogeneous are households?

Across 2,497 observed grocery households, median visit count is 47 (P10–P90 11–129), median basket count 51, median recency six days (0–71), and median cumulative sales 1,295.19 (212.83–4,245.19). Median household averages are 24.39 recorded sales and 8.99 product lines per qualifying basket. Totals include unequal exposure lengths.

Completed gaps pool frequent households disproportionately. The median of household median gaps is seven days (P10–P90 3–22.5) among 2,479 households. For 2,469 with at least two gaps the coefficient of variation (sample SD / mean) ranges from 0.66 at P10 to 1.63 at P90, median 0.95. Very short histories make dispersion fragile.

- Entry matters. Block 1 has 465 active grocery households versus 1,948 in block 5. For 2,489 homes observed by day 336, including subsequent zeros, mean visit days change from 13.94 to 14.03 between 337–448 and 449–560. Mean sales fall from 426.49 to 418.68. Pearson correlations are 0.850 for visit counts and 0.862 for sales. Despite aggregate stability, 1,095 visit less often, 871 decline on both measures and 166 have no later visit.
- Relative week position 5 has 24,768 visits versus 20,525 at position 1, with 80 occurrences each. No calendar weekday is assumed. For a common cohort observed by 112, three matched blocks 364 days apart show 7,863→8,117, 7,977→7,889 and 7,715→7,836 visits. This limited overlap cannot establish a stable annual cycle.

## Eligibility alternatives

At cutoffs 280, 364 and 448, require a first grocery observation by the beginning of the previous 112 days inclusive. This limits delayed entry without assuming uninterrupted visibility. At those dates 13, 7 and 5 already-seen households respectively lack sufficient elapsed time. Compare later return without using it for eligibility.

| Minimum history | Eligible at 280 / 364 / 448 | At least one visit in next 56 days |
|---|---|---|
| 4 days | 1,911 / 1,885 / 1,924 | 95.1–96.4% |
| 8 days | 1,474 / 1,459 / 1,496 | 97.6–98.7% |
| 8 days in at least 3 of 4 blocks | 1,452 / 1,450 / 1,484 | 98.1–98.8% |
| 16 days | 811 / 838 / 859 | 99.0–99.5% |

Four days preserve broader coverage. Eight spread days reduce concentrated shopping bursts but select highly active households. Sixteen days leave very few nonreturns. Compare coverage and event support before preferring stricter regularity. These snapshots are distinct from the common-spell sample below.

## Inactivity and observed resumption

Start once per qualifying shopping date d in 113–414. Require five completed gaps by d. This leaves 87,933 of 92,011 starting visits. Calculate personal limits from gaps ending by d, capped at 90 days. A crossing requires no visit through d+T inclusive, and return means shopping during the following 28 or 56 days. Every starting date can accommodate 90+56 days by 560. A missing next visit counts as no observed return within that window only. The last day of a completed gap is never used to set its own threshold.

| Rule | Crossings | Unique homes | Back in 28 days | Back in 56 days | 95% interval for 56-day rate |
|---|---:|---:|---:|---:|---:|
| 14 | 8,673 | 2,027 | 82.16% | 92.15% | 91.52–92.79% |
| 28 | 3,020 | 1,405 | 67.09% | 83.44% | 82.05–84.78% |
| 42 | 1,547 | 986 | 55.98% | 75.89% | 73.62–77.95% |
| 56 | 994 | 739 | 49.70% | 69.01% | 66.07–71.75% |
| 90 | 436 | 394 | 34.86% | 55.05% | 50.67–59.63% |
| Twice historical median | 15,202 | 2,207 | 91.71% | 96.24% | 95.88–96.60% |
| Historical P90 | 9,014 | 2,058 | 90.75% | 95.34% | 94.84–95.84% |
| Three times median, floor 28 | 2,297 | 1,247 | 66.83% | 82.67% | 81.18–84.22% |

Intervals resample crossing households with all their spells 1,000 times (seed 42). They reflect sampling variation conditional on observed households, not common calendar shocks or uncertainty about missing visits. Equal household weighting yields 80.64% for 28 days. Splitting starts at day 263 gives 83.06% versus 83.73% for 28 days and 66.67% versus 70.67% for 56 days. Follow-up periods overlap. These comparisons are descriptive.

The constrained rule reduces crossings by 723 versus 28 days while the observed return fraction changes by less than a percentage point. Short personal rules could support monitoring, but treating every crossing as lost demand risks unnecessary incentives. Longer rules select different spells and delay contact. The returns include existing marketing exposure. They cannot quantify untreated demand or intervention lift.

## A · Category disengagement

Compare department–commodity pairs bought on at least three days in 337–448 against 449–560. Of 34,449 pairs, 21,028 decline in both frequency and sales. Conditioning on prior activity induces regression toward the mean. Of 4,258 absent pairs, 3,839 still show at least four overall grocery days. These are pairs, not distinct households.

Of those continuing shoppers' absent pairs, 1,260 lack five completed category gaps by 448. Among the rest, 782 with historical P90 at most 56 days and 214 with longer P90 exceed twice their own P90 by the last subsequent grocery visit. These 996 pairs warrant closer review. The screen is deliberately conservative for slower cycles. Stone fruit records 1,254, 142 and 1,433 household-days in days 113–196, 337–420 and 477–560 for the early cohort. This example was selected for its pronounced rebound. Account for seasonal timing and product substitution before suggesting category action. There is no observation of competitor switching.

## B · Replenishment support

Through day 448, 27,612 of 764,903 household–product pairs (3.6%) have five completed gaps versus 49,543 of 184,735 category pairs (26.8%). Among supported pairs, median typical gaps are 21.5 and 21 days and median CVs are 0.822 and 0.826 respectively. Only 2,813 product and 3,690 category pairs combine five gaps with CV at most 0.5. This illustrative stability filter does not certify forecast quality. Category fallback increases coverage but may combine unrelated needs. Later compare timing estimates against future purchases and abstain when both histories are erratic.

## C · Incentives and persistence

Among positive-unit grocery lines, 882,196 carry only a retail adjustment (mean absolute amount 1.07), 793,522 have none and 19,330 carry a coupon adjustment. Separate manufacturer, match and loyalty interpretations remain provisional. A nonzero adjustment can include a reversal. An unadjusted line does not prove a full market price.

- Adjusted grocery days through 532 average 12.30 lines and 33.39 sales versus 2.11 and 7.22 without adjustments. Return within 28 days is 95.6% versus 94.9%. Larger baskets mechanically increase the chance of an adjustment.
- Among homes active on at least four days in 337–448, 467 have adjusted line share ≥60% and 248 below 40%. The former average 18.5→18.0 shopping days and 67.4→69.4 unadjusted lines, the latter 15.1→14.4 days and 89.0→79.3 lines. Rising share with fewer unadjusted lines occurs in 94 and 105 respectively. These bands are exploratory and subject to regression toward the mean.
- Eighteen completed campaigns cover 4,259 assignments and 1,428 households. There are 508 redeemed assignments across 325 homes. Restricting campaign ends to day 504 leaves 295 redeemed and 2,503 other assignments. Grocery shopping occurs in both subsequent 28-day periods for 290 and 2,255 respectively. Only 111 and 967 also show a wholly unadjusted visit in the second period. Three and 96 pause in the first period after activity in the preceding 28 days through campaign end.

Campaigns may overlap, assignments repeat, and redemption is selected. Campaign events include unmatched products. Persistence is observable. Sustainable recovery attributable to incentives, customer intent and optimal tapering are unresolved.

## D · Reliability and later safeguards

For the 28-day rule, sparse histories (0–4 gaps) have 67.2% observed return within 56 days. With 15+ gaps this is 91.8% at CV below one versus 83.3% at CV of one or more. A household can change bands. The 801 profiled homes have 82 median shopping days versus 32 for 1,696 unprofiled. Requiring demographics would select unusually active shoppers. The 5,726 unlabeled department lines and missing promotion coverage also constrain attribution.

Monitor rather than discount when intervals are sparse or unstable, seasonality is plausible, or an adjustment cannot be linked. Abstain from monetary decisions when incremental effect or cost is unknown. For future review consider historical recency relative to cadence, frequency and spend changes, basket size, category gaps, adjustment mix and history support. Recompute as of each cutoff. Exclude future visits, full-panel endpoints, ever-eligible product flags, future campaign outcomes, global quantity cutoffs and post-event recovery. Allow complete outcome windows and separate overlapping training and evaluation periods. No labels, fitted features, models or interventions were created.
