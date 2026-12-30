# Phase 9 · Incentive dependency and sustainable recovery

[Executed notebook](notebooks/09_Incentive_Dependency.ipynb) · [Methods](incentive_dependency.py) · [Tests](test_incentive_dependency.py) · [Reproduction](README.md)

## Finding and scope

Shopping history provides a useful benchmark for monitoring a returning household. Adding adjustment and campaign history worsened average probability accuracy. Keep observed adjustment reliance descriptive. The records cannot establish who needs a discount, whether a household would have returned without one or what happens after verified withdrawal.

This development study starts at merged PR #7 (10d47f2). All 49 baseline checks passed before implementation and all 57 passed afterwards. We preserve the Phase 4 churn cohort and earlier forecasts. This separate recovery cohort includes occasional shoppers. All anchors, features and labels use days 1–560. Days 561–711 remain sealed. Model comparisons inform development choices only.

## What the records establish

A visit is a household date with positive quantity on at least one grocery line, including zero sales. An adjusted line has a recorded retail, coupon or matching adjustment. Plain means no such adjustment recorded on that line. A mixed basket can contribute to both measures. Sales below are recorded values. Signed adjustments remain separate, including one positive retail entry. Neither manufacturer funding nor incremental retailer cost, gross margin or discount percentage can be recovered reliably from the coupon and match fields.

| retail | coupon | matched | n | sales | per_line | retail_amt | coupon_amt | match_amt |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| False | False | False | 793522 | 2257379.9200 | 2.8448 | 0.0000 | 0.0000 | 0.0000 |
| False | True | False | 2032 | 8610.9400 | 4.2377 | 0.0000 | -3014.6100 | 0.0000 |
| False | True | True | 4119 | 11868.0700 | 2.8813 | 0.0000 | -2152.1000 | -1749.5700 |
| True | False | False | 882196 | 2305124.9900 | 2.6129 | -943858.9900 | 0.0000 | 0.0000 |
| True | True | False | 5755 | 27406.7900 | 4.7623 | -14231.9200 | -9343.8800 | 0.0000 |
| True | True | True | 7424 | 19714.0900 | 2.6555 | -8123.7000 | -4171.1200 | -3304.3500 |

Of 19,330 coupon lines, 11,543 have matching adjustments. The lower mean sales per retail-only line compared with plain lines could reflect product and quantity mix. A redemption is a separate event. Among 1,313 recorded events, 185 lack an eligible same-day product, 432 have an eligible product without linked discount evidence and 696 permit a possible match. Even a match leaves attribution uncertain. Ten lack a grocery visit and 17 fall outside the completed campaign evidence. Conversely 8,421 coupon-adjusted grocery dates lack a redemption record.

The historical store, product and week comparison stops at day 546 to avoid incomplete promotional coverage. A nonzero code suggests potential exposure. Of 390,039 such lines 85.0% were adjusted versus 43.2% of 1,259,161 unmatched lines. Neither exposure nor absence is verified. These retrospective context fields stay outside prediction.

| kind | campaigns | assignments | homes | shortest | longest | events | redeemed_assignments |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TypeA | 4 | 2846 | 1379 | 41 | 49 | 1138.0000 | 421.0000 |
| TypeB | 11 | 1324 | 781 | 33 | 62 | 154.0000 | 83.0000 |
| TypeC | 3 | 89 | 86 | 33 | 64 | 4.0000 | 4.0000 |

Assignment indicates inclusion in a campaign. We retain completed campaigns with inclusive dates. Across 1,428 assigned homes we compare the union of assigned windows with remaining calendar time from day 224 through 560, counting overlapping dates once. Rates per 28 household-days include dates without visits. Plain counts days containing a plain line.

| inside_window | homes | calendar_days | visits28 | plain28 | sales28 |
| --- | --- | --- | --- | --- | --- |
| False | 1428 | 310664.0000 | 4.7350 | 4.1610 | 145.2262 |
| True | 1428 | 170572.0000 | 5.4451 | 4.8127 | 175.6524 |

Higher activity inside these windows could reflect targeting, seasonality or prior activity. For assignments with complete follow-up, the table compares an equal length preceding period, the campaign and the following 56 days in visits per 28 days. Overlap measures concurrent assignment. Type A redeemers already shopped more frequently before the campaign. Four Type C redeemed observations cannot support generalisation.

| kind | group | n | homes | overlap | before | during | after | sustained |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TypeA | Assigned only | 1544 | 1096 | 0.2254 | 5.0890 | 5.1040 | 4.9851 | 0.8795 |
| TypeA | Redeemed | 225 | 198 | 0.3156 | 6.4081 | 6.2951 | 6.3733 | 0.9778 |
| TypeB | Assigned only | 874 | 588 | 0.6499 | 5.9127 | 5.7347 | 5.7569 | 0.9336 |
| TypeB | Redeemed | 66 | 56 | 0.6818 | 5.4300 | 5.9478 | 5.8712 | 1.0000 |
| TypeC | Assigned only | 85 | 84 | 0.9412 | 6.7163 | 6.5779 | 6.0941 | 0.9529 |
| TypeC | Redeemed | 4 | 4 | 1.0000 | 7.2760 | 9.5646 | 8.2500 | 1.0000 |

## Two time origins

A reactivation is the first visit after at least 28 complete absent days since a previous visit, starting on day 113 to allow 112 days of history. Coupon takes precedence over retail on the return date. Plain requires no recorded adjustment that day. We observe 5,682 events across 1,793 households. The second analysis starts at campaign end for every assignment, including households that never return. Redemption status is fixed by that date. Selecting only subsequent visitors would exclude immediate failures.

Day zero never counts toward follow-up. For each horizon we require the entire next window, even after early success. We compare any visit, two distinct visit dates and at least one date in each half. Quiet28 records any run of 28 absent days including the terminal gap. Censored rows contribute to counts only. Longer windows change both the eligible population and opportunity to visit. Rows represent events and can overlap within households.

### After reactivation

| group | days | complete | censored | homes | any_return | two_visits | both_halves | quiet28 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Coupon | 28 | 228 | 13 | 185 | 0.7281 | 0.4123 | 0.3026 | 0.2719 |
| Plain | 28 | 781 | 51 | 565 | 0.6697 | 0.3752 | 0.2650 | 0.3303 |
| Retail | 28 | 4295 | 314 | 1679 | 0.7022 | 0.4235 | 0.3043 | 0.2978 |
| Coupon | 56 | 207 | 34 | 169 | 0.8841 | 0.7295 | 0.5942 | 0.4879 |
| Plain | 56 | 727 | 105 | 539 | 0.8336 | 0.6369 | 0.4856 | 0.6066 |
| Retail | 56 | 4042 | 567 | 1648 | 0.8558 | 0.6742 | 0.5398 | 0.5510 |
| Coupon | 84 | 193 | 48 | 159 | 0.9275 | 0.8446 | 0.7461 | 0.6269 |
| Plain | 84 | 684 | 148 | 515 | 0.9050 | 0.7661 | 0.6111 | 0.7398 |
| Retail | 84 | 3749 | 860 | 1621 | 0.9146 | 0.7994 | 0.6804 | 0.6756 |

The primary 56-day measure requires continued activity across two four-week periods. Of 4,976 complete events, 2,658 (53.4%) meet it and 728 have no further visit. Another 706 have incomplete observation. Among successes 451 also contain a fresh lapse, leaving 2207 under a stricter uninterrupted definition. A late first return can satisfy one measure and fail another.

### After campaign completion

| group | days | complete | censored | homes | any_return | two_visits | both_halves | quiet28 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Assigned only | 28 | 2870 | 881 | 1285 | 0.9422 | 0.8603 | 0.7833 | 0.0578 |
| Redeemed | 28 | 312 | 196 | 228 | 0.9872 | 0.9423 | 0.9199 | 0.0128 |
| Assigned only | 56 | 2503 | 1248 | 1248 | 0.9756 | 0.9457 | 0.9009 | 0.1382 |
| Redeemed | 56 | 295 | 213 | 222 | 1.0000 | 0.9966 | 0.9831 | 0.0373 |
| Assigned only | 84 | 2390 | 1361 | 1234 | 0.9824 | 0.9695 | 0.9322 | 0.1983 |
| Redeemed | 84 | 285 | 223 | 222 | 1.0000 | 1.0000 | 0.9895 | 0.0772 |

At 56 days 290 of 295 redeemed assignments meet the two-half definition versus 2,255 of 2,503 without recorded redemption. All 295 have later adjusted and plain purchases, including 50 without another observed overlapping assignment in follow-up. Campaign end therefore gives no clean withdrawal comparison. The rows below separate subsequent assignment evidence from later transactions.

| group | later_assignment | n | redemption | adjusted | plain | sustained |
| --- | --- | --- | --- | --- | --- | --- |
| Assigned only | False | 629 | 0.0000 | 0.9269 | 0.9300 | 0.8172 |
| Assigned only | True | 1874 | 0.1099 | 0.9835 | 0.9845 | 0.9290 |
| Redeemed | False | 50 | 0.0000 | 1.0000 | 1.0000 | 0.9800 |
| Redeemed | True | 245 | 0.4000 | 1.0000 | 1.0000 | 0.9837 |

### Composition of sustained reactivations

Each fraction below conditions on sustained events. Any plain line is weaker evidence than a whole plain day. Mean share averages the event-level fraction of adjusted follow-up lines.

| group | sustained_n | any_adj | any_plain | plain_day | mean_share |
| --- | --- | --- | --- | --- | --- |
| Coupon | 123 | 1.0000 | 0.9919 | 0.3171 | 0.5565 |
| Plain | 353 | 0.9688 | 0.9972 | 0.6091 | 0.4740 |
| Retail | 2182 | 0.9913 | 0.9927 | 0.4510 | 0.5122 |

![Fortnightly purchasing trajectories and probability calibration](phase9_recovery.png)

The first two panels hold the fully observed 84-day cohort fixed. Solid curves show any visit in each fortnight and dashed curves require a plain line. Households can reappear in later blocks. The right panel compares predicted and observed recovery by probability bin. Small extreme bins can produce large deviations.

## How sensitive is reliance to measurement?

We calculate prior adjusted lines divided by all lines over the preceding 112 days. Of 4,976 complete events 517 lack a denominator. Keep these unknown. Only 22 of 4,459 supported histories contain a prior redemption. Alternative thresholds, day-level measures and changes between successive 56-day blocks give different groups. The required silence before return mechanically reduces recent plain activity. Sales are historical and uncertainty grows when a handful of lines determines the share.

| definition | present | n | freq | sales | share | plain_change | sustained |
| --- | --- | --- | --- | --- | --- | --- | --- |
| share ≥40% | False | 993 | 3.9325 | 49.3200 | 0.2617 | -1.3726 | 0.4965 |
| share ≥40% | True | 3466 | 5.0889 | 106.0400 | 0.5899 | -1.5779 | 0.5750 |
| share ≥60% | False | 3086 | 5.0292 | 98.6400 | 0.4236 | -1.6854 | 0.5710 |
| share ≥60% | True | 1373 | 4.3867 | 76.5300 | 0.7263 | -1.1879 | 0.5273 |
| share ≥80% | False | 4165 | 5.0010 | 98.3400 | 0.4887 | -1.6173 | 0.5690 |
| share ≥80% | True | 294 | 2.4286 | 21.9900 | 0.9147 | -0.3265 | 0.3946 |
| any coupon line | False | 3787 | 4.4486 | 76.1400 | 0.5064 | -1.3779 | 0.5421 |
| any coupon line | True | 672 | 6.9881 | 220.5600 | 0.5752 | -2.4018 | 0.6443 |
| any redemption | False | 4437 | 4.8125 | 90.9600 | 0.5165 | -1.5290 | 0.5565 |
| any redemption | True | 22 | 8.6364 | 392.2600 | 0.5737 | -2.1818 | 0.7727 |
| all-adjusted days ≥half | False | 4027 | 5.0206 | 103.8600 | 0.4902 | -1.6556 | 0.5674 |
| all-adjusted days ≥half | True | 432 | 3.0671 | 20.8850 | 0.7647 | -0.3819 | 0.4653 |
| any-adjusted days ≥half | False | 243 | 3.1029 | 15.9600 | 0.1239 | -1.0782 | 0.4280 |
| any-adjusted days ≥half | True | 4216 | 4.9310 | 98.3200 | 0.5394 | -1.5583 | 0.5650 |
| share rising ≥10pp | False | 1920 | 6.6208 | 156.3800 | 0.5164 | -1.6203 | 0.6240 |
| share rising ≥10pp | True | 820 | 5.8866 | 112.0200 | 0.5224 | -1.9854 | 0.5963 |
| fewer plain days | False | 1506 | 3.3101 | 57.6850 | 0.5437 | 0.8586 | 0.5259 |
| fewer plain days | True | 2953 | 5.6072 | 114.8100 | 0.5031 | -2.7514 | 0.5737 |

The apparent direction changes between 40% and 80%. At 80% the flagged group averages only 2.43 visits. No stable binary customer label follows. Category mix also matters. The most common department and commodity histories with at least three visit dates show large differences between soft drinks and milk. Comparable histories allow a share comparison across blocks. Repeated households and overlapping categories preclude adding counts across rows.

| dept | cat | rows | homes | adjusted | coupon | comparable | rising | plain_change |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GROCERY | SOFT DRINKS | 1124 | 731 | 0.6318 | 0.0176 | 822 | 0.3370 | -0.8132 |
| GROCERY | FLUID MILK PRODUCTS | 1106 | 771 | 0.4467 | 0.0018 | 873 | 0.3528 | -1.0552 |
| GROCERY | BAKED BREAD/BUNS/ROLLS | 971 | 675 | 0.6873 | 0.0059 | 761 | 0.3771 | -0.6478 |
| GROCERY | CHEESE | 707 | 506 | 0.7821 | 0.0057 | 528 | 0.3390 | -0.4385 |
| GROCERY | BAG SNACKS | 601 | 449 | 0.5303 | 0.0045 | 440 | 0.4114 | -0.7554 |
| MEAT | BEEF | 506 | 385 | 0.4731 | 0.0000 | 388 | 0.4098 | -0.8755 |
| PRODUCE | TROPICAL FRUIT | 422 | 314 | 0.1780 | 0.0000 | 308 | 0.2208 | -1.3436 |
| GROCERY | REFRGRATD JUICES/DRNKS | 342 | 266 | 0.6863 | 0.0034 | 262 | 0.2595 | -0.5760 |
| GROCERY | COLD CEREAL | 300 | 242 | 0.6479 | 0.0190 | 230 | 0.3261 | -0.6567 |
| MEAT-PCKGD | LUNCHMEAT | 297 | 232 | 0.5606 | 0.0073 | 217 | 0.3456 | -0.7441 |

### Common support

Compare prior share at least 60% versus lower, then any adjustment on return versus plain. Low and high are weighted two-half recovery rates using the same stratum sizes on both sides. Require five observations per side. Activity bands use 1–2, 3–5 and 6+ prior visits, value splits at 100 recorded sales units, assignment indicates prior campaign history, period splits at day 336 and category uses the dominant historical line mix.

| contrast | strata | groups | rows | low | high |
| --- | --- | --- | --- | --- | --- |
| high | activity | 3 | 4459 | 0.5645 | 0.5387 |
| high | activity + value + assigned + period | 18 | 4428 | 0.5637 | 0.5417 |
| high | activity + value + assigned + period + dept + cat | 67 | 1902 | 0.5952 | 0.5425 |
| adjusted | activity | 3 | 4459 | 0.5140 | 0.5652 |
| adjusted | activity + value + assigned + period | 14 | 4309 | 0.5170 | 0.5638 |
| adjusted | activity + value + assigned + period + dept + cat | 21 | 822 | 0.5854 | 0.5818 |

The apparent advantage of an adjusted return disappears with category controls, but coverage falls to 822 rows. Changing the population can itself change the contrast. Residual targeting, stockpiling, shopping elsewhere, price variation and unobserved need remain plausible explanations.

### Personal cadence

With at least five historical gaps, compare absence to three times the median gap rounded up and bounded to 28–90 days. Another indicates an earlier lapse. Pace requires at least the ceiling of 56 divided by the historical median gap in visit days.

| late_return | another | n | homes | median_gap | sustained | pace_met | relapse |
| --- | --- | --- | --- | --- | --- | --- | --- |
| False | False | 55 | 55 | 14.0000 | 0.7636 | 0.4727 | 0.3273 |
| False | True | 872 | 482 | 18.0000 | 0.5183 | 0.3693 | 0.5849 |
| True | False | 676 | 676 | 5.7500 | 0.7056 | 0.1065 | 0.3595 |
| True | True | 1887 | 1007 | 8.0000 | 0.5628 | 0.1341 | 0.5390 |

Frequent shoppers returning late can shop in both halves yet rarely regain their earlier pace. Retain cadence as context. Requiring five gaps excludes many of the sparsest histories.

## Forecast at close of the return day

We score 2,911 episodes from 1,452 households. The outcome is a visit in each of the next two 28-day blocks. No model addresses the chance of initial return. For each validation block, training requires return day plus 56 strictly before block start. The prior uses training prevalence. Single-variable logistic models use prior frequency, elapsed time since previous shopping or historical adjustment share. History adds recent frequency, gap count and median, previous lapses, sales, line volume, variety and return-day line count. The extension adds adjustment composition, plain and fully adjusted days, changes, redemptions, campaign counts and return-day adjustment evidence.

Training alone determines usable columns, medians, missing indicators and scaling. Numeric fields use inverse hyperbolic sine before standardisation. Logistic regularisation is fixed at C=0.1. No validation-based tuning or calibration fitting occurs. Fixed rules below measure positive predictive value and recall within assessable cases.

| rule | assessed | flagged | precision | recall |
| --- | --- | --- | --- | --- |
| ≥5 previous visits | 2911 | 1148 | 0.7134 | 0.5260 |
| ≤42 elapsed days | 2911 | 1319 | 0.6262 | 0.5305 |
| prior share ≥60% | 2548 | 724 | 0.5387 | 0.2722 |
| adjusted return | 2911 | 2493 | 0.5459 | 0.8741 |

### Equal-weight fold means

Higher average precision (AP) and ROC area indicate better ranking. Lower Brier score, logarithmic loss and weighted absolute calibration error (ECE) indicate better probability performance. A constant prevalence forecast can have low calibration error while providing no ranking.

| method | AP | ROC | Brier | loss | ECE |
| --- | --- | --- | --- | --- | --- |
| Frequency | 0.6914 | 0.6768 | 0.2286 | 0.6492 | 0.0389 |
| History | 0.7113 | 0.6801 | 0.2251 | 0.6407 | 0.0283 |
| History+adjustments | 0.7057 | 0.6681 | 0.2296 | 0.6514 | 0.0348 |
| Prior | 0.5347 | 0.5000 | 0.2488 | 0.6908 | 0.0088 |
| Recency | 0.6306 | 0.6197 | 0.2389 | 0.6713 | 0.0280 |
| Share | 0.5370 | 0.5471 | 0.2437 | 0.6804 | 0.0119 |

### History across time

| start | stop | train | n | rate | estimate | AP | ROC | Brier | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 280 | 335 | 1338 | 731 | 0.5308 | 0.5585 | 0.7259 | 0.6860 | 0.2248 | 0.0374 |
| 336 | 391 | 2065 | 739 | 0.5440 | 0.5199 | 0.7161 | 0.6883 | 0.2232 | 0.0240 |
| 392 | 447 | 2796 | 693 | 0.5253 | 0.5171 | 0.6912 | 0.6651 | 0.2285 | 0.0246 |
| 448 | 504 | 3535 | 748 | 0.5388 | 0.5321 | 0.7120 | 0.6812 | 0.2238 | 0.0270 |

The third block has the lowest AP. Across pooled predictions, reliability by occupied probability bin is shown below. Aggregate agreement can hide subgroup errors.

| n | predicted | observed |
| --- | --- | --- |
| 345 | 0.2645 | 0.2899 |
| 1776 | 0.4981 | 0.4944 |
| 790 | 0.7253 | 0.7329 |

### Paired household uncertainty

We resample households 1,000 times, retaining all their scored episodes together. The table gives pooled 95% percentile intervals for AP and Brier score and differences from History. These condition on fitted predictions and observed calendar periods. They omit refitting variation, future regime changes and shared campaign shocks.

| model | APlo | APhi | Blo | Bhi | deltaAPlo | deltaAPhi | deltaBlo | deltaBhi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Prior | 0.5131 | 0.5597 | 0.2474 | 0.2502 | -0.1983 | -0.1522 | 0.0187 | 0.0292 |
| Frequency | 0.6719 | 0.7240 | 0.2243 | 0.2326 | -0.0248 | -0.0003 | 0.0010 | 0.0067 |
| Recency | 0.6087 | 0.6638 | 0.2346 | 0.2429 | -0.0952 | -0.0551 | 0.0108 | 0.0171 |
| Share | 0.5189 | 0.5724 | 0.2408 | 0.2463 | -0.1894 | -0.1398 | 0.0143 | 0.0234 |
| History | 0.6849 | 0.7337 | 0.2196 | 0.2301 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| History+adjustments | 0.6788 | 0.7280 | 0.2238 | 0.2347 | -0.0173 | 0.0033 | 0.0018 | 0.0075 |

The extended model's AP difference spans zero and its Brier difference is consistently positive. Prefer History for research monitoring and frequency as the simpler comparator. Share alone ranks close to chance. Evidence for improvement over frequency is modest.

| segment | band | n | rate | estimate | AP | ROC | Brier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| support | 0–1 | 732 | 0.3579 | 0.3457 | 0.4244 | 0.5723 | 0.2281 |
| support | 2–4 | 1031 | 0.4617 | 0.5072 | 0.5057 | 0.5558 | 0.2499 |
| support | 5+ | 1148 | 0.7134 | 0.6732 | 0.7988 | 0.6084 | 0.2007 |
| anchor | Coupon | 122 | 0.6066 | 0.5477 | 0.8098 | 0.7249 | 0.2100 |
| anchor | Plain | 418 | 0.4689 | 0.5013 | 0.6692 | 0.6877 | 0.2244 |
| anchor | Retail | 2371 | 0.5428 | 0.5367 | 0.7110 | 0.6723 | 0.2259 |
| repeat | False | 370 | 0.6649 | 0.6225 | 0.8489 | 0.7712 | 0.1761 |
| repeat | True | 2541 | 0.5159 | 0.5189 | 0.6655 | 0.6536 | 0.2321 |
| value | False | 1295 | 0.4548 | 0.4970 | 0.5445 | 0.6008 | 0.2430 |
| value | True | 1253 | 0.6736 | 0.6401 | 0.7949 | 0.6549 | 0.2073 |
| value | unknown | 363 | 0.3416 | 0.2842 | 0.4598 | 0.5863 | 0.2220 |

Within the 0–1 visit segment ranking is weak. The 2–4 group is overpredicted and the frequent group underpredicted. Even a strong AP in the coupon subset rests on only 122 events. Preserve sample counts, missingness, calibration gaps and evidence age alongside any score. With sparse history, withhold a reliance assessment. Conflicting signals warrant observation and review.

## Earlier forecasts at a common decision date

At existing validation cutoffs we find 1,732 household dates with a reactivation in the last 28 days including the cutoff. Of these 1,079 match the earlier eligible population. Refresh history through that date and restart follow-up the next day. We use existing out-of-time scores, replaying frozen Phase 8 routing if needed. Each grouping below repartitions the same sample. Risk is overall nonreturn, conditional is selected category disengagement given continued grocery activity and repeat14 is the selected replenishment probability. Empty entries indicate unavailable evidence.

| group | band | n | share | risk | matched | conditional | repeat14 | sustained | relapse |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| overall | False | 887 | 0.5177 | 0.0680 | 642 | 0.1794 | 0.4001 | 0.7035 | 0.4273 |
| overall | True | 192 | 0.4813 | 0.1633 | 72 | 0.2965 | 0.3171 | 0.4427 | 0.6719 |
| category | False | 621 | 0.5233 | 0.0652 | 621 | 0.1622 | 0.4477 | 0.7391 | 0.4010 |
| category | True | 93 | 0.5022 | 0.1100 | 93 | 0.3847 | 0.3389 | 0.6452 | 0.4946 |
| category | unmatched | 365 | 0.4931 | 0.1122 | 0 | — | 0.2870 | 0.5205 | 0.5836 |
| replenishment | Abstain | 27 | 0.3877 | 0.1592 | 0 | — | — | 0.5185 | 0.6667 |
| replenishment | Broad | 167 | 0.4992 | 0.1221 | 0 | — | 0.2898 | 0.4790 | 0.6108 |
| replenishment | Category | 426 | 0.5175 | 0.0909 | 318 | 0.2420 | 0.3954 | 0.6385 | 0.4953 |
| replenishment | Product | 459 | 0.5170 | 0.0615 | 396 | 0.1504 | 0.4134 | 0.7473 | 0.3856 |
| timing state | Category risk | 64 | 0.5116 | 0.0869 | 64 | 0.3700 | 0.3458 | 0.7188 | 0.4375 |
| timing state | Insufficient | 110 | 0.4936 | 0.0913 | 0 | — | 0.3009 | 0.5909 | 0.5455 |
| timing state | Irregular | 235 | 0.5130 | 0.0633 | 183 | 0.1586 | 0.4276 | 0.7191 | 0.4213 |
| timing state | Later | 220 | 0.5241 | 0.0620 | 176 | 0.1767 | 0.3928 | 0.6818 | 0.4545 |
| timing state | Overall risk | 192 | 0.4813 | 0.1633 | 72 | 0.2965 | 0.3171 | 0.4427 | 0.6719 |
| timing state | Overdue | 133 | 0.5176 | 0.0706 | 106 | 0.1634 | 0.3973 | 0.7293 | 0.3759 |
| timing state | Upcoming | 125 | 0.5398 | 0.0543 | 113 | 0.1243 | 0.4733 | 0.7760 | 0.3360 |
| prior value | False | 294 | 0.4969 | 0.1253 | 105 | 0.2751 | 0.3234 | 0.5034 | 0.6259 |
| prior value | True | 785 | 0.5166 | 0.0698 | 609 | 0.1767 | 0.4080 | 0.7146 | 0.4127 |
| support | False | 190 | 0.5092 | 0.1377 | 71 | 0.2346 | 0.3121 | 0.4737 | 0.6632 |
| support | True | 889 | 0.5117 | 0.0737 | 643 | 0.1864 | 0.4010 | 0.6963 | 0.4297 |
| reliance | False | 810 | 0.4557 | 0.0841 | 521 | 0.1876 | 0.3853 | 0.6617 | 0.4605 |
| reliance | True | 269 | 0.6785 | 0.0876 | 193 | 0.2010 | 0.3900 | 0.6431 | 0.5019 |

The highest overall risk band has 44.3% sustained purchasing versus 70.4% elsewhere. Category scores match 714 dates. Missing category evidence cannot be interpreted as low risk. Product routes show higher sustained activity than category routes, consistent with differences in history support. Timing may help define a reminder experiment. None of these forecasts measures incentive responsiveness.

## Six anonymised observations

We deliberately selected examples by observed pattern, taking the middle case by historical value or subsequent visit count for campaigns. These retrospective illustrations cannot estimate prevalence. Days count visit dates, shares count adjusted lines and both denotes visits in each half of 56 days.

| case | day | inactive | prior_days | prior_share | anchor_share | next_days | next_share | plain_days | both | quiet28 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Coupon at return | 330 | 42.0000 | 6.0000 | 0.5385 | 0.4762 | 5.0000 | 0.5000 | 5.0000 | 1.0000 | 0.0000 |
| Temporary | 335 | 49.0000 | 2.0000 | 0.3043 | 0.8000 | 0.0000 | — | 0.0000 | 0.0000 | 1.0000 |
| High share | 407 | 55.0000 | 11.0000 | 0.8158 | 0.5000 | 10.0000 | 0.6786 | 6.0000 | 1.0000 | 0.0000 |
| Few adjustments | 258 | 31.0000 | 3.0000 | 0.3333 | 0.0000 | 3.0000 | 0.1667 | 3.0000 | 1.0000 | 1.0000 |
| Sparse | 223 | 34.0000 | 1.0000 | 0.3333 | 1.0000 | 5.0000 | 0.5962 | 4.0000 | 1.0000 | 0.0000 |
| Campaign ended | 264 | — | — | — | — | 11.0000 | 0.5734 | 11.0000 | 1.0000 | 0.0000 |

The coupon return leads to five further visits with mixed evidence. The temporary return has 80% adjusted lines and no further visit. The high-share case continues shopping as the share declines. The low-adjustment case also has a 28-day lapse, showing the importance of cadence. A single prior date gives little basis for inferring reliance even after later recovery. The campaign example has plain lines on every subsequent visit alongside many adjusted lines.

## What an adaptive policy would need to test

| Candidate stage | Observable reason to study a transition | Missing evidence |
|---|---|---|
| Monitor without an offer | Stable cadence and continued purchases | Randomised comparison under usual store promotions |
| Reminder first | Reliable replenishment timing and a missed expected visit | Delivery, attention and incremental reminder effect |
| Constant offer | Repeated lapses despite reminders | Response, funding, margin and displacement |
| Initial offer then taper | Activity resumes across multiple periods | Randomised amounts and durations, including constant and zero arms |
| Conditional withdrawal | Cadence recovers and whole plain days recur | Verified offer expiry and concurrent promotion logs |
| Monitor after withdrawal | Observe complete 28, 56 and 84 day windows | Persistence and delayed substitution |
| Reintervention study | Renewed lapse relative to personal history | Randomised repeat contact, fatigue and contact limits |

A hypothetical 20% → 10% → 0% scenario could be compared with fixed alternatives under explicit response and cost assumptions. No percentage or duration has empirical optimality here. Future work should randomise eligible households at defined decision times, log assignment and delivery separately from use, retain nonredeemers in assigned groups and predefine sustained outcomes and net margin. Sequential decisions need comparable eligible controls at each stage. Historical return under the observed mix of promotions cannot supply an untreated counterfactual. No recommendation engine or optimisation was implemented.
