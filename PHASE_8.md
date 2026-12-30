# Phase 8 · Which grocery purchase might recur, and when?

**Recommendation for review.** Rank prior purchases by regularised logistic estimates of a repeat within 14 days. Show the seven-day and four-week forecasts alongside that score. When a product has too little history, explicitly switch to a category forecast. Retain the simple repeat-frequency ranking as a fallback benchmark. Use estimated time windows in preference to precise due dates.

[Executed notebook with all fold results](notebooks/08_Replenishment_Intelligence.ipynb) · [Implementation](replenishment.py) · [Tests](test_replenishment.py) · [Reproduction](README.md)

## Objective and scope

Predict future observed purchases among recent candidates. Shopping intervals cannot reveal consumption, inventory, unmet need or whether a reminder would change behaviour. No discounts, treatment assignment or retention policy are evaluated. These are development comparisons selected on the same dates, with no independent final estimate. Days 561–711 remain locked. No Phase 1–7 definition or model was changed.

## Methodology

### Population, clocks and follow-up

Use the Phase 4 positive-unit grocery definition with qualifying free items, first grocery observation by t−111 and ≥4 distinct shopping dates in [t−111,t]. Within each household include every named department–commodity category and each exact product purchased in those 112 days. Group multiple same-day purchases once per candidate. The household denominator includes all qualifying grocery activity. We cannot evaluate discovery of new items or returns to items outside this candidate pool.

Build features at days 224, 280, 336, 392, 448 and 504. Only the last five are scored. One row means one household, candidate and origin. There are **1,332,769 product rows and 505,210 category rows** over 9,581 household decisions per grain. Most product rows (833,949) have only one observed purchase. Repeated pairs and households are expected.

All history ends at t before lagging. Compute gaps between completed distinct shopping dates. The open interval contributes elapsed time and never enters the gap average. The label is any repeat in (t,t+w] for w = 7, 14 or 28. A visit exactly on the boundary counts. All anchors have complete follow-up through at most day 532. A missing wait indicates right censoring after 28 days. It is a known negative within all three windows and conveys nothing about later purchases. Include grocery nonreturners. Only observed repeats enter timing errors. Long completed gaps are underrepresented early, and selecting returns within 28 days favours short predictions.

### Candidate methods

1. Rank by historical distinct households purchasing the item, most recent purchase or distinct dates purchased in 112 days. Popularity is computed as of the origin. A category is always a department–commodity pair.
2. For candidates with ≥3 completed gaps, predict the next wait as the cycle minus elapsed time, with a minimum of one day. Compare the population median of completed gaps for that item across households, household mean, median, exponentially weighted mean (latest weight one then multiply by .75 per older gap), and a robust trimean (Q1 + twice median + Q3)/4. The population includes the focal history and weights frequent buyers more. These clocks can miss long overdue returns.
3. Estimate empirical event rates from mature earlier anchors. Frequency bands start at 1, 2, 3, 5, 8 and 12 purchase days. Empirical uses these with elapsed-day bands starting at 0, 7, 14, 28, 56 and 84. Pooled uses frequency with the parent category. Shrink toward the training event rate with 20 and 50 pseudo-observations respectively. Unseen cells use that rate. These fixed choices limit noisy sparse cells.
4. Fit separate L2 logistic models (C=.1) per grain, origin and horizon using only rows whose window ends by the origin. A common fixed model avoids an extensive search. Inputs include elapsed time, recent frequency, support, first-to-last span, household grocery activity, popularity, population and household gaps, recent weighting, CV, last-three versus earlier gap ratio, last quantity relative to the earlier median, prior-year activity, relative recency and purchasing-day share. Use log(1+x) with −.5 for missing values, then fit standardisation on training only. No identities or churn scores enter the model.

### Reading the numbers

P1 is the proportion of first choices that return. P3 is hits divided by available slots up to three, R3 is hits divided by **all eligible candidate repeats**. Each method ranks the same candidates within each household-date, breaking ties with a common seed-42 permutation. AP is average precision over pairs. Brier and log loss assess probabilities. ECE weights absolute gaps in the Phase 6 fixed reliability bins. Probability precision and recall without a rank use .5, with precision undefined if no flags. The notebook includes these, reliability counts and per-date results.

## Results

![Window ranking and support trade-offs](phase8_comparison.png)

### Which item? Equal-weight date means at 14 days

| grain | method | AP | P1 | P3 | R3 | Brier | loss | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product | empirical | 0.2706 | 0.3869 | 0.3208 | 0.1118 | 0.0509 | 0.1976 | 0.0034 |
| product | logistic | 0.3052 | 0.4170 | 0.3416 | 0.1191 | 0.0504 | 0.1919 | 0.0094 |
| product | pooled | 0.2557 | 0.3887 | 0.3155 | 0.1101 | 0.0521 | 0.2006 | 0.0054 |
| product | popular | 0.1200 | 0.2648 | 0.1992 | 0.0695 | — | — | — |
| product | recent | 0.1143 | 0.1271 | 0.1228 | 0.0428 | — | — | — |
| product | repeat | 0.2419 | 0.3895 | 0.3224 | 0.1124 | — | — | — |
| category | empirical | 0.4900 | 0.5427 | 0.4824 | 0.1254 | 0.1428 | 0.4519 | 0.0110 |
| category | logistic | 0.5265 | 0.5814 | 0.5161 | 0.1341 | 0.1408 | 0.4435 | 0.0296 |
| category | pooled | 0.4895 | 0.5604 | 0.4969 | 0.1292 | 0.1453 | 0.4569 | 0.0173 |
| category | popular | 0.3317 | 0.4939 | 0.4526 | 0.1176 | — | — | — |
| category | recent | 0.3267 | 0.3135 | 0.3024 | 0.0786 | — | — | — |
| category | repeat | 0.4768 | 0.5598 | 0.4936 | 0.1282 | — | — | — |

**Performance by window.** Same date weighting, logistic scores only. A longer window naturally includes more returns, so higher hit rates alone do not identify optimal reminder timing. Fourteen days is a practical middle horizon for review, not an estimated causal optimum.

| grain | days | P1 | R1 | P3 | R3 | precision | recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| product | 7 | 0.2690 | 0.0573 | 0.2127 | 0.1360 | 0.5525 | 0.0577 |
| product | 14 | 0.4170 | 0.0485 | 0.3416 | 0.1191 | 0.5835 | 0.1228 |
| product | 28 | 0.5662 | 0.0386 | 0.4847 | 0.0992 | 0.6184 | 0.1991 |
| category | 7 | 0.4015 | 0.0608 | 0.3435 | 0.1560 | 0.5772 | 0.1495 |
| category | 14 | 0.5814 | 0.0504 | 0.5161 | 0.1341 | 0.6068 | 0.3332 |
| category | 28 | 0.7385 | 0.0401 | 0.6820 | 0.1110 | 0.6543 | 0.5251 |

**Chronological stability.** The following table reports the first-choice hit rate separately at each origin. Pooled P1 later in the table weights household decisions equally instead of weighting dates equally.

| grain | method | 280 | 336 | 392 | 448 | 504 | pooled | hits |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| category | empirical | 0.5426 | 0.5702 | 0.5471 | 0.5270 | 0.5267 | 0.5425 | 5198 |
| category | logistic | 0.5965 | 0.5909 | 0.5788 | 0.5629 | 0.5780 | 0.5814 | 5570 |
| category | pooled | 0.5667 | 0.5723 | 0.5540 | 0.5504 | 0.5587 | 0.5604 | 5369 |
| category | popular | 0.4966 | 0.5130 | 0.4757 | 0.4865 | 0.4977 | 0.4939 | 4732 |
| category | recent | 0.2993 | 0.3174 | 0.3122 | 0.3238 | 0.3149 | 0.3135 | 3004 |
| category | repeat | 0.5709 | 0.5803 | 0.5598 | 0.5395 | 0.5485 | 0.5596 | 5362 |
| product | empirical | 0.3799 | 0.3990 | 0.3947 | 0.3820 | 0.3789 | 0.3868 | 3706 |
| product | logistic | 0.4103 | 0.4171 | 0.4291 | 0.4101 | 0.4185 | 0.4170 | 3995 |
| product | pooled | 0.3741 | 0.4001 | 0.3931 | 0.3872 | 0.3890 | 0.3887 | 3724 |
| product | popular | 0.2433 | 0.2591 | 0.2593 | 0.2890 | 0.2732 | 0.2649 | 2538 |
| product | recent | 0.1230 | 0.1373 | 0.1127 | 0.1377 | 0.1249 | 0.1271 | 1218 |
| product | repeat | 0.3878 | 0.4028 | 0.4042 | 0.3789 | 0.3738 | 0.3893 | 3730 |

For 14-day logistic ranking, the empirical cell rates had smaller average calibration gaps at both grains despite weaker ranking. High-ranked candidates can be overconfident even when all-pair Brier scores look favourable. Do not interpret these estimates as reliable intervention probabilities.

### Household uncertainty

Pooled top-one hit rates over 9,581 household decisions, with 95% percentile intervals from 1,000 paired household bootstrap draws (seed 42). Retain every category, product and date belonging to each resampled household. Differences subtract logistic P1. These intervals condition on fitted scores and fixed dates, excluding refitting, calendar shock and selection uncertainty.

| grain | method | low | high | diff_low | diff_high |
| --- | --- | --- | --- | --- | --- |
| product | logistic | 0.4033 | 0.4309 | 0.0000 | 0.0000 |
| product | repeat | 0.3732 | 0.4004 | -0.0369 | -0.0240 |
| product | empirical | 0.3696 | 0.3967 | -0.0413 | -0.0266 |
| product | pooled | 0.3761 | 0.4012 | -0.0353 | -0.0210 |
| product | recent | 0.1218 | 0.1369 | -0.2995 | -0.2752 |
| category | logistic | 0.5672 | 0.5943 | 0.0000 | 0.0000 |
| category | repeat | 0.5445 | 0.5725 | -0.0279 | -0.0170 |
| category | empirical | 0.5280 | 0.5557 | -0.0463 | -0.0327 |
| category | pooled | 0.5467 | 0.5740 | -0.0270 | -0.0152 |
| category | recent | 0.3058 | 0.3278 | -0.2767 | -0.2522 |

Repeat frequency was competitive but its paired difference from logistic remained negative at both grains. The modest advantage should be weighed against operational complexity.

### When? Conditional timing accuracy

Pooled across dates for ≥3 completed gaps. The same 64,811 product and 136,214 category returns are used for each method at that grain. Errors are in days. Clock precision and recall at 14 days include unresolved pairs. See the notebook for 7 and 28 days.

| grain | method | MAE | MedAE | precision | recall |
| --- | --- | --- | --- | --- | --- |
| product | population | 11.3726 | 9.0000 | 0.2192 | 0.7110 |
| product | mean_gap | 16.2513 | 11.0000 | 0.2365 | 0.5845 |
| product | median_gap | 12.9953 | 9.0000 | 0.2420 | 0.7484 |
| product | weighted | 16.0098 | 11.0000 | 0.2439 | 0.6053 |
| product | robust | 13.4373 | 9.7500 | 0.2433 | 0.7053 |
| category | population | 9.4626 | 8.0000 | 0.3195 | 0.8229 |
| category | mean_gap | 14.1778 | 9.8571 | 0.3651 | 0.6314 |
| category | median_gap | 11.7376 | 8.0000 | 0.3589 | 0.7810 |
| category | weighted | 13.9568 | 9.5174 | 0.3719 | 0.6533 |
| category | robust | 12.0399 | 8.5000 | 0.3626 | 0.7430 |

The population clock beats the individual mean on timing MAE. Weighting recent intervals helps little and the trimean does not consistently improve on the median. The median clock's high recall partly reflects declaring overdue candidates due tomorrow. Errors can exceed 28 days because a historical clock can predict a much later return.

As a separate check, condition on a return by 28 days. Compare always predicting day 14, the household median clock capped at 28, and a conditional expected return time. The latter distributes probability across days 1–7, 8–14 and 15–28 at midpoints 4, 11 and 21.5 and divides by predicted 28-day probability. Cumulative maxima repair crossing window estimates only for this calculation (0 product and 10 category rows). This is a coarse conditional summary and could be misleading for candidates unlikely to return.

| grain | method | MAE | MedAE |
| --- | --- | --- | --- |
| product | constant14 | 7.0427 | 7.0000 |
| product | window_mean | 6.5434 | 6.2911 |
| product | median_capped | 9.9817 | 8.5000 |
| category | constant14 | 7.1145 | 7.0000 |
| category | window_mean | 6.4011 | 6.0288 |
| category | median_capped | 9.4703 | 8.0000 |

The fixed-day baseline beats uncapped cycles on this selected population. Even the window estimate reduces its error by less than a day. Precise depletion dates are unsupported.

### Coverage versus reliability

Pooled over scored anchors. Pairs is the supported count, coverage uses all recent candidates at that grain, homes_at_cut counts household dates with any supported candidate. MAE and MedAE are for the household median clock among observed repeats. Rate14 is the event fraction among supported pairs. CV is sample standard deviation divided by mean completed gap.

| grain | min_gaps | max_cv | pairs | coverage | homes_at_cut | MAE | MedAE | rate14 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product | 3 | all | 182512 | 0.1369 | 8714 | 12.9953 | 9.0000 | 0.2238 |
| product | 3 | 1.0000 | 131788 | 0.0989 | 8285 | 13.8962 | 10.0000 | 0.2244 |
| product | 3 | 0.5000 | 29138 | 0.0219 | 6166 | 14.4781 | 10.0000 | 0.2032 |
| product | 5 | all | 95069 | 0.0713 | 7596 | 9.9850 | 8.0000 | 0.2983 |
| product | 5 | 1.0000 | 67479 | 0.0506 | 7004 | 10.2445 | 8.0000 | 0.3013 |
| product | 5 | 0.5000 | 10283 | 0.0077 | 3723 | 9.8614 | 7.0000 | 0.3057 |
| product | 8 | all | 45902 | 0.0344 | 6126 | 8.4065 | 6.5000 | 0.3907 |
| product | 8 | 1.0000 | 32342 | 0.0243 | 5419 | 8.4144 | 6.5000 | 0.3983 |
| product | 8 | 0.5000 | 3801 | 0.0029 | 1862 | 7.5421 | 5.0000 | 0.4391 |
| category | 3 | all | 275946 | 0.5462 | 9429 | 11.7376 | 8.0000 | 0.3215 |
| category | 3 | 1.0000 | 203231 | 0.4023 | 9190 | 12.2635 | 8.0000 | 0.3272 |
| category | 3 | 0.5000 | 33134 | 0.0656 | 7358 | 14.3596 | 9.0000 | 0.2850 |
| category | 5 | all | 191483 | 0.3790 | 8989 | 9.6055 | 7.0000 | 0.3835 |
| category | 5 | 1.0000 | 141058 | 0.2792 | 8498 | 9.7379 | 7.0000 | 0.3920 |
| category | 5 | 0.5000 | 16254 | 0.0322 | 5064 | 9.8767 | 7.0000 | 0.3922 |
| category | 8 | all | 118379 | 0.2343 | 8072 | 8.2464 | 6.0000 | 0.4632 |
| category | 8 | 1.0000 | 88251 | 0.1747 | 7363 | 8.1882 | 6.0000 | 0.4745 |
| category | 8 | 0.5000 | 7972 | 0.0158 | 2951 | 7.3499 | 5.0000 | 0.5206 |

Five intervals give a useful compromise between timing error and evidence coverage. Eight improve conditional timing but sharply reduce product reach. At three intervals, restricting CV to .5 actually raises product MAE from 13.00 to 14.48 days and category MAE from 11.74 to 14.36. CV remains an uncertainty flag. No universal regularity exclusion is justified. These are different populations, so lower errors do not prove a benefit for any particular household.

### Cadence, quantities, seasonality and substitution

- At ≥3 gaps, frequent (median ≤14 days) versus slow (>28 days) product histories have 14-day rates of 36.6% versus 14.9%. Category rates are 52.6% versus 19.8%. The regular product group (CV ≤1) has median span 216 days and median household mean and median gaps of 37.8 and 32 days. Irregular product histories still repeat within 14 days in 22.3% of cases versus 22.4% for regular ones.
- Where the latest three gaps average more than 1.5 times earlier gaps, product return within 14 days is 20.4%, versus 29.7% for ratios below two thirds. Category figures are 27.9% and 37.9%. These comparisons overlap support and frequency differences.
- For the same product with ≥3 gaps, last-day quantity at least twice the median of prior purchase days gives 22.0% returns versus 22.4% otherwise. This weak contrast cannot establish stockpiling. Units are never compared across products. For categories the quantity proxy is distinct products per purchase day, a breadth measure.
- Where history reaches t−363, compare activity in [t−363,t−336], the forward 28-day window shifted back 364 days. Product return in 14 days is 26.2% with prior-year activity versus 11.8% without. One comparable block confounds frequency and seasonality. The notebook also contrasts spans below and above 56 days.
- Of 182,512 supported product rows, 127,922 have a category return within 28 days. Another SKU appears first on 79,680 rows (same-day ties favour the focal SKU). In 63,111 rows the category returns without the product. These are pair counts, potentially several per basket, and only possible substitution.

**Category-specific horizon sensitivity.** Use seven days for population median gaps ≤7, fourteen for gaps through 14 and 28 otherwise, including missing population clocks. Compare observed and predicted rates on the chosen horizon, with the same group's fixed 14-day rate for context.

| days | pairs | event | estimate | Brier | fixed14 |
| --- | --- | --- | --- | --- | --- |
| 7 | 8508 | 0.3005 | 0.3569 | 0.1705 | 0.4525 |
| 14 | 78858 | 0.3518 | 0.3830 | 0.1745 | 0.3518 |
| 28 | 417844 | 0.3143 | 0.3526 | 0.1782 | 0.1891 |

The four-week band dominates. Changing the event definition prevents direct comparison of Brier scores as a model-selection criterion. Keep common windows for benchmarking.

## Interpretation and routing

### One forecast per household decision

At each date, first seek the highest 14-day logistic product score with enough completed gaps and score ≥.20. If none qualifies, search separately for the best eligible category. The category need not contain the household's highest-ranked unsupported SKU. Never infer a particular product from this result. Otherwise report only broader context from the highest earlier category-by-frequency rate ≥.20 among previously bought categories seen by ≥100 historical households. Abstain completely when no tier applies. The floor and breadth requirement are exploratory review constraints, not calibrated confidence guarantees. Ties use stable candidate order.

The denominator for coverage is 9,581 household decisions. Estimate is the mean selected probability and hit14 the observed return fraction at the specified grain. Do not combine product and category hits into a single success rate.

| minimum | level | count | coverage | estimate | hit14 |
| --- | --- | --- | --- | --- | --- |
| 3 | Abstain | 97 | 0.0101 | — | — |
| 3 | Broad | 246 | 0.0257 | 0.2593 | 0.1463 |
| 3 | Category | 1669 | 0.1742 | 0.3713 | 0.2888 |
| 3 | Product | 7569 | 0.7900 | 0.5594 | 0.4964 |
| 5 | Abstain | 102 | 0.0106 | — | — |
| 5 | Broad | 600 | 0.0626 | 0.2993 | 0.2050 |
| 5 | Category | 1877 | 0.1959 | 0.4252 | 0.3378 |
| 5 | Product | 7002 | 0.7308 | 0.5816 | 0.5206 |
| 8 | Abstain | 108 | 0.0113 | — | — |
| 8 | Broad | 1448 | 0.1511 | 0.3418 | 0.2514 |
| 8 | Category | 2095 | 0.2187 | 0.5184 | 0.4263 |
| 8 | Product | 5930 | 0.6189 | 0.6237 | 0.5631 |

At five gaps, 7,002 decisions support an exact product. First-choice precision for this subset is 52.1%, below its 58.2% average prediction. At eight gaps precision rises to 56.3% but 1,072 fewer decisions get product forecasts. At three gaps product coverage increases by 567 at the cost of 2.4 percentage points in precision. These comparisons change both the recommended items and population. The five-gap choice is a compromise for **specificity**, not an optimum or a gate on scoring the full panel. Category fallback adds 1,877 decisions. The remaining 702 lack sufficient evidence for a personalised forecast.

**Broad tier sensitivity.** On the same 600 residual decisions, rank categories meeting the breadth requirement by each method. This cohort was selected using the pooled rate, so the comparison is exploratory and favours its availability.

| method | slots | hit14 |
| --- | --- | --- |
| pooled14 | 600 | 0.2050 |
| freq | 600 | 0.1783 |
| logistic14 | 600 | 0.1917 |

The pooled estimate is nearly 30% versus 20.5% observed. The small hit-rate advantage over the alternatives is insufficient to treat it as a reliable personal reminder. Keep this tier contextual only. Do not apply Phase 7's unsuccessful hard exclusion policy to irregular histories.

### Interactions with previous predictions

After ranking, join previously saved out-of-time predictions by date and household, plus department and commodity for category risk. Use the same seeded top decile as the earlier phases. Assign a descriptive state in priority order.

1. Overall risk means top-decile Phase 6 forest risk of no grocery return in 56 days.
2. Category risk means top-decile Phase 7 logistic score among eligible categories at that date. That score is conditional on continued grocery visits. It does not estimate unconditional partial lapse. Missing Phase 7 matches carry no category-risk claim.
3. Insufficient means only a broad estimate or abstention.
4. Irregular means gap CV above one.
5. Overdue means elapsed time exceeds the historical median.
6. Upcoming means the historical median is due now or within 14 days. Later covers remaining candidates.

Each row below pools decisions. Risk is the mean Phase 6 score. Matched counts available Phase 7 scores and conditional averages those matches only. Forecast and observed refer to the 14-day repeat at the stated grain. High-risk precedence can place abstentions in overall risk.

| state | level | n | risk | matched | conditional | forecast | observed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Category risk | Category | 175 | 0.0813 | 175 | 0.3749 | 0.3476 | 0.2800 |
| Category risk | Product | 83 | 0.0581 | 83 | 0.3705 | 0.2892 | 0.1566 |
| Insufficient | Abstain | 26 | 0.0967 | 0 | — | — | — |
| Insufficient | Broad | 335 | 0.0829 | 0 | — | 0.3116 | 0.2328 |
| Irregular | Category | 520 | 0.0524 | 451 | 0.1632 | 0.4824 | 0.3962 |
| Irregular | Product | 1916 | 0.0195 | 1826 | 0.0681 | 0.5760 | 0.5204 |
| Later | Category | 274 | 0.0562 | 217 | 0.1838 | 0.4163 | 0.2591 |
| Later | Product | 874 | 0.0228 | 822 | 0.1084 | 0.4448 | 0.3307 |
| Overall risk | Abstain | 76 | 0.2111 | 0 | — | — | — |
| Overall risk | Broad | 265 | 0.2003 | 2 | 0.4538 | 0.2837 | 0.1698 |
| Overall risk | Category | 399 | 0.1925 | 264 | 0.3709 | 0.3338 | 0.2556 |
| Overall risk | Product | 216 | 0.2038 | 183 | 0.2668 | 0.3608 | 0.1713 |
| Overdue | Category | 239 | 0.0667 | 182 | 0.1714 | 0.4353 | 0.3640 |
| Overdue | Product | 1305 | 0.0262 | 1269 | 0.0749 | 0.5406 | 0.4759 |
| Upcoming | Category | 270 | 0.0463 | 243 | 0.1397 | 0.5006 | 0.4407 |
| Upcoming | Product | 2608 | 0.0104 | 2581 | 0.0411 | 0.6797 | 0.6472 |

Among routine upcoming products 64.7% return in 14 days. Even 47.6% of overdue products return without any new system action. Existing marketing may still affect purchases. In contrast, 17.1% of product selections in the overall-risk group return. Ranking and support differ across these groups. The results cannot show how much a reminder would change return behaviour.

### Anonymised cases

Select the middle score in each indicated group. Recovery is deliberately retrospective and requires an observed return by 14 days. Suppress household and product identifiers. Age, median and wait are in days. A blank wait means no repeat observed within 28 days. Scores have different horizons and should not be added.

| example | cut | level | category | gaps | age | median | cv | estimate | overall | conditional | wait |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Routine | 280 | Product | EGGS | 12.0000 | 3.0000 | 15.0000 | 0.7904 | 0.7088 | 0.0034 | 0.0312 | 2.0000 |
| Fallback | 448 | Category | SOFT DRINKS | 11.0000 | 15.0000 | 26.0000 | 0.8718 | 0.4923 | 0.0676 | 0.1489 | — |
| Recovery | 280 | Product | FLUID MILK PRODUCTS | 12.0000 | 17.0000 | 14.0000 | 0.7884 | 0.6106 | 0.0495 | 0.0576 | 12.0000 |
| Irregular | 448 | Category | SOFT DRINKS | 6.0000 | 2.0000 | 13.5000 | 1.9331 | 0.5361 | 0.0150 | 0.1854 | 21.0000 |
| Disengagement | 392 | Category | SALAD BAR | 6.0000 | 24.0000 | 31.0000 | 1.0913 | 0.3233 | 0.1000 | 0.4623 | 14.0000 |
| Overall | 392 | Category | SOFT DRINKS | 5.0000 | 41.0000 | 35.0000 | 0.6522 | 0.3153 | 0.2477 | 0.4480 | — |

- The egg product had 12 completed gaps. It repeated two days later even though the median clock suggested another twelve days.
- The soft-drink fallback at day 448 refers to the category only. No repeat occurred within 28 days despite a near-.49 two-week score.
- The milk product was three days beyond its median at the forecast date and returned twelve days later. Overdue behaviour alone does not establish churn.
- The irregular soft-drink history repeated on day +21, missing the two-week window.
- Salad bar combined elevated conditional disengagement risk and a two-week purchase opportunity. A purchase exactly at day +14 counts. This is a candidate for human review rather than evidence of a discount effect.
- The elevated overall-risk example had no observed category repeat during follow-up. Nothing here establishes permanent departure.

## Decision and limitations

Prioritise reviewing historical product relevance and timing before considering generic incentives. A common repeat may happen anyway. No randomised treatment, intervention cost or inventory observation identifies incremental benefit. Do not dispatch a reminder, select an incentive, or infer actual stock levels from these scores.

Use window ranking with five-gap product specificity, labelled category fallback and uncertainty indicators. Keep frequency as the simple comparator, monitor score overstatement and abstain from personalised claims with only broad evidence. Performance may change with availability, promotion exposure, season, unobserved stores, and new households. A single annual reference and five decision dates cannot establish robust seasonality.

[README](README.md) gives the local and Colab workflow. All five notebook code cells executed locally. All 42 existing tests passed before implementation and all 49 passed afterward. New checks exercise historical isolation, censoring boundaries, date gates, fallback specificity, tie capacity, cohort alignment, prediction mutation and category containment. Hosted Colab remains unverified. No earlier model was refitted for replenishment. No Phase 9 work was performed.
