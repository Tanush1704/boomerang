# Phase 6 · Predicting an eight-week grocery lapse

**Decision for review.** Rank eligible households with the random forest at an illustrative 10% capacity. Keep the three-variable RFM logistic regression as the fallback and the 28-day alert as a monitoring benchmark. Across five dates the forest identified **186 of 380** subsequent lapses in **956** slots. RFM identified 176 and the budget-matched alert 152. These are repeated household decisions. The ten extra cases versus RFM are small relative to uncertainty. No estimate here measures customers saved.

[Executed notebook](notebooks/06_Churn_Modeling.ipynb) · [Every model and date](PHASE_6_FOLDS.md) · [Estimation](modeling.py) · [Evaluation](evaluation.py) · [Tests](test_modeling.py)

## Objective and evidence boundary

Estimate the probability of no positive-unit grocery visit over (t, t+56] after four or more distinct qualifying days in [t−111,t] and a first qualifying date by t−111. Same-day baskets count once for eligibility. Preserve qualifying free goods. Fuel alone does not reset this clock. A return exactly 56 days later counts. Observed lapse may reflect seasonality, shopping elsewhere or incomplete observation.

These are **development model-selection results**. Prior EDA, definition choices, feature design and this comparison use the same development history. The model chosen after comparison has no unbiased final performance estimate yet. No Phase 6 decision used days 561–711. Only the unchanged preparation and integrity checks ran across the original archive. No final-mode calls, downstream policy experiments or final refit were made.

### Release reconciliation

Concatenating the supplied aa–af parts yielded 188,047,722 bytes and SHA-256 `8def7216cb77b52fc0b013d4673cd1c890fc405594177bd833989d37f6dc0a86`. All 16 members passed CRC. The existing preparation rebuilt 13 tables and the manifest. The Phase 5 functions regenerated separate X and y with 11,357 unique (cut,h) pairs, 57 raw predictors, 475 positives and 2,267 households. The original 28 tests passed before modelling.

**Handover correction.** Both earlier figures for eight days with spread were erroneous. The committed [Phase 4 table](PHASE_4.md) and a fresh run of `churn.snapshots`, `eligible(...,"8 spread")` and `target(...,56)` agree on **8,670 snapshots, 1,904 households, 144 lapses, 8,526 returns (1.66% positive)**. Spread means activity in at least three of four 28-day blocks. This sensitivity has a regression test. The primary four-day cohort is unchanged.

## Methodology

Day 224 supplies the first 1,776 training observations and 95 events. The remaining 9,581 observations and 380 events receive one out-of-time prediction per uncalibrated model. Repeated households are intentional for existing-customer forecasting. The same household may contribute at multiple dates. Keys align rows only.

| Origin | Mature training rows | Training lapses | Scored | Lapses | Earlier calibration rows / lapses | Post-transform columns / rank | High-correlation pairs |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 280 | 1,776 | 95 | 1,911 | 94 | 0 / 0 | 55 / 50 | 23 |
| 336 | 3,687 | 189 | 1,887 | 68 | 1,911 / 94 | 60 / 54 | 23 |
| 392 | 5,574 | 257 | 1,890 | 64 | 3,798 / 162 | 60 / 54 | 22 |
| 448 | 7,464 | 321 | 1,924 | 69 | 5,688 / 226 | 60 / 55 | 24 |
| 504 | 9,388 | 390 | 1,969 | 85 | 7,612 / 295 | 60 / 55 | 24 |

At each origin, only training cutoffs with cut + 56 ≤ origin enter. The Phase 5 fold function refits median imputation, distinct missingness flags and removal of empty or constant columns separately per predictor set. All scaling uses training data. No IDs, target, future waiting times or retrospective diagnostic fields enter. Every score at a date is fixed before that date's labels enter the calibration history.

### Fixed candidates

No hyperparameter search, random validation splits, class rebalancing or supervised feature selection. With only 95 initial events, fixed conservative settings limit selection variance. Native prevalence matters for probability quality. Seed 42 controls trees, tie lotteries and resampling.

- **Prior** uses the mature training rate. **Alert** is a binary flag at recency ≥28 and has no probability loss. **Recency** and **RFM** fit logistic models using 112-day recency alone or with shopping days and recorded sales.
- **Logistic** standardises inputs and uses L2 regularisation with C = 0.1, up to 2,000 iterations. All logistic ablations use identical settings.
- **Forest** averages 200 bootstrap trees with square-root feature sampling and at least 15 rows per leaf. **ForestCore** is an additional sensitivity excluding adjustments, campaign and redemption variables, motivated by sparse marketing evidence. It was added after the first comparison and is exploratory.
- **Boost** uses 100 histogram boosting iterations, learning rate 0.05, seven leaves, minimum 30 rows per leaf and L2 penalty 2. Internal early stopping is disabled to avoid a random validation subset.

### Metrics and capacity

AP sums precision weighted by recall increments. Trapezoidal PR area is secondary because linear interpolation across ties can be optimistic. It is omitted for binary and constant scores. ROC area measures general ranking. Brier is mean squared probability error. Log loss penalises confident errors. ECE weights absolute bin gaps by frequency, with edges 0, .01, .02, .04, .08, .16, .32, .64 and 1. Low ECE alone can reward uninformative prevalence forecasts.

At each date allocate exactly floor(budget × eligible count) slots. Rank descending, breaking ties via the same seeded permutation of sorted keys for every model. The alert prioritises all flagged households first and draws within the boundary tier, including unflagged households if needed to fill capacity. Prior therefore represents one lottery realisation, whose expected recall is approximately the capacity fraction. No optimisation of tie order. The uncapped rule is evaluated separately.

## Results

![Ranking by date, capacity recall and calibration](phase6_comparison.png)

Equal-weight means across five dates. R5, R10 and R20 are recall at each percentage capacity. P10 is precision at 10%. Each date has its own denominator.

| model | AP | PRarea | ROC | Brier | loss | ECE | R5 | R10 | R20 | P10 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| +Category | 0.2173 | 0.2115 | 0.8545 | 0.0345 | 0.1323 | 0.0101 | 0.3235 | 0.4618 | 0.6867 | 0.1828 |
| +Timing | 0.2197 | 0.2138 | 0.8565 | 0.0344 | 0.1315 | 0.0105 | 0.3217 | 0.4669 | 0.6969 | 0.1849 |
| Alert | 0.0995 | — | 0.6531 | — | — | — | 0.2462 | 0.4000 | 0.4731 | 0.1590 |
| Behavior | 0.2162 | 0.2102 | 0.8564 | 0.0345 | 0.1320 | 0.0099 | 0.3180 | 0.4587 | 0.6940 | 0.1817 |
| Boost | 0.2040 | 0.1978 | 0.8625 | 0.0348 | 0.1310 | 0.0098 | 0.2719 | 0.4613 | 0.7118 | 0.1827 |
| Forest | 0.2146 | 0.2080 | 0.8641 | 0.0342 | 0.1326 | 0.0094 | 0.3121 | 0.4904 | 0.7220 | 0.1942 |
| ForestCore | 0.2205 | 0.2141 | 0.8651 | 0.0342 | 0.1323 | 0.0098 | 0.3151 | 0.4866 | 0.7250 | 0.1922 |
| Logistic | 0.2145 | 0.2080 | 0.8557 | 0.0346 | 0.1322 | 0.0104 | 0.3022 | 0.4587 | 0.6990 | 0.1818 |
| NoChange | 0.2162 | 0.2097 | 0.8566 | 0.0345 | 0.1319 | 0.0104 | 0.2985 | 0.4649 | 0.7145 | 0.1849 |
| NoSupport | 0.2090 | 0.2036 | 0.8532 | 0.0346 | 0.1327 | 0.0101 | 0.2764 | 0.4504 | 0.6977 | 0.1797 |
| Prior | 0.0396 | — | 0.5000 | 0.0381 | 0.1674 | 0.0081 | 0.0771 | 0.1335 | 0.2082 | 0.0534 |
| RFM | 0.1958 | 0.1885 | 0.8463 | 0.0350 | 0.1364 | 0.0136 | 0.2938 | 0.4594 | 0.6760 | 0.1839 |
| Recency | 0.1770 | 0.1722 | 0.7845 | 0.0358 | 0.1476 | 0.0136 | 0.2841 | 0.4278 | 0.5856 | 0.1705 |

At 5%, 10% and 20% respectively, pooled forest counts were **118/477**, **186/956** and **274/1,914** lapses per available slots. RFM found 112, 176 and 256. The budgeted alert found 94, 152 and 179. Averaging per-date recall differs slightly from dividing pooled counts by 380. The forest's mean top-decile lift was 4.91× the contemporaneous event rate.

The uncapped alert flagged 685 observations and found 139 lapses (20.3% precision, 36.6% recall). Its Phase 4 count of 170 includes the initial training date. A 0.5 forest threshold catches just one event. That diagnostic illustrates why the operational choice here is a capacity rank. The top decile is an illustrative review queue with 770 observed returns among 956 slots. Financial benefit would require separate evidence on incremental response, contribution and costs. There is no basis for automatic offers.

### Chronological calibration

Refit a regularised sigmoid (C = 1) on prior out-of-time log odds clipped at probabilities 10⁻⁶ and 1−10⁻⁶. Require two earlier dates and at least 100 observations per class to avoid relying on a single calendar regime. Days 280 and 336 have insufficient evidence. Only compare raw and adjusted probabilities at 392, 448 and 504 (5,783 rows, 218 events). Stars indicate sigmoid adjustment.

| model | AP | Brier | loss | ECE |
| --- | --- | --- | --- | --- |
| Boost | 0.215551 | 0.032561 | 0.123349 | 0.007394 |
| Boost\* | 0.215551 | 0.032609 | 0.123704 | 0.008762 |
| Forest | 0.212402 | 0.032582 | 0.129342 | 0.009327 |
| Forest\* | 0.212402 | 0.032601 | 0.125864 | 0.008468 |
| Logistic | 0.215460 | 0.032809 | 0.127236 | 0.009379 |
| Logistic\* | 0.215460 | 0.032768 | 0.126711 | 0.008332 |
| RFM | 0.178353 | 0.033671 | 0.131784 | 0.012161 |
| RFM\* | 0.178353 | 0.033929 | 0.131959 | 0.011202 |

The forest improves in log loss and ECE but Brier is essentially flat and slightly worse. Boost has the lowest raw log loss here and worsens after adjustment. Ranking is unchanged on these dates. Retain raw forest rankings and treat sigmoid probabilities as a sensitivity until stability is established. The reliability plot pools matched dates and the notebook shows counts per bin. Sparse high-risk bins cannot establish reliable calibration.

## Interpretation and robustness

### Household uncertainty

The table gives 95% percentile intervals from 1,000 paired household bootstrap draws. Each draw assigns one multiplicity per household across all dates and models, then recomputes date means, using all tied scores together for weighted AP. Recall uses fixed outreach lists. Delta compares AP with RFM in the same draw.

| model | AP_low | R10_low | Brier_low | AP_high | R10_high | Brier_high | delta_AP_low | delta_AP_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| RFM | 0.1712 | 0.4095 | 0.0314 | 0.2424 | 0.5116 | 0.0384 | 0.0000 | 0.0000 |
| Forest | 0.1860 | 0.4381 | 0.0309 | 0.2645 | 0.5421 | 0.0374 | -0.0024 | 0.0393 |
| Boost | 0.1762 | 0.4118 | 0.0313 | 0.2519 | 0.5124 | 0.0380 | -0.0194 | 0.0320 |
| Logistic | 0.1869 | 0.4060 | 0.0310 | 0.2668 | 0.5072 | 0.0380 | -0.0099 | 0.0434 |
| Behavior | 0.1878 | 0.4072 | 0.0310 | 0.2687 | 0.5101 | 0.0379 | -0.0075 | 0.0444 |
| Recency | 0.1522 | 0.3803 | 0.0321 | 0.2217 | 0.4794 | 0.0394 | -0.0313 | -0.0073 |
| ForestCore | 0.1920 | 0.4359 | 0.0309 | 0.2691 | 0.5388 | 0.0374 | 0.0028 | 0.0461 |

The full forest's paired AP difference spans zero. The exploratory ForestCore interval is positive, but this additional comparison followed inspection of the first results. Intervals condition on fitted models, observed dates and the selected specification. They exclude retraining, multiple-comparison and common calendar shock uncertainty. Five dates cannot establish seasonal generalisation.

### What changes the ranking?

- Moving from recency to RFM raises AP from .1770 to .1958. **Behavior** adds multi-window basket measures, historical gaps, trends and variability without marketing or category/timing variables (.2162). **+Category** adds five category measures (.2173). **+Timing** adds the remaining 11 timing and support fields (.2197). Full logistic adds the adjustment and marketing family (.2145). Small differences cannot establish the effectiveness of category actions or reminders.
- **NoSupport** removes nine history, variability and timing-support fields from full logistic. AP falls to .2090 and top-decile recall to .4504. These overlapping group comparisons do not identify individual feature effects.
- **NoChange** removes the four explicit change columns (.2162 AP). For example, the 28-day sales difference equals twice recent 28-day sales minus 56-day sales. Each full training fold has 22–24 pairs with absolute Pearson correlation ≥.90 and a rank deficit after centring. Regularisation stabilises predictions but individual coefficient signs are unreliable. Diagnostics use training rows only.
- ForestCore raises AP from .2146 to .2205 while top-decile recall moves from .4904 to .4867. Marketing variables have no clear advantage here. Keep the reduced forest as a sensitivity if availability changes. Do not infer causal returns from historical discounts.

### Time and subgroups

Forest AP ranges from .1648 at 392 to .2369 at 448. Its top-decile recall ranges from .4468 to .5362. RFM leads the full forest on top-decile recall at the first two dates. The forest leads at the next three. Event prevalence, available history and training sample size change together. Completed campaign coverage grows from zero at the first training date to 63.1% by 504. These fields may encode time. The end-of-day availability of assignments and a stable catalogue remain assumptions.

Pooled forest diagnostics across scored dates mix calendar periods and repeat households. They are descriptive checks, with no subgroup tuning.

| group | present | n | events | rate | predicted | AP | Brier |
| --- | --- | --- | --- | --- | --- | --- | --- |
| sparse | False | 9563 | 372 | 0.0389 | 0.0445 | 0.2000 | 0.0338 |
| sparse | True | 18 | 8 | 0.4444 | 0.2111 | 0.7412 | 0.2769 |
| timing | False | 1036 | 138 | 0.1332 | 0.1251 | 0.2817 | 0.1077 |
| timing | True | 8545 | 242 | 0.0283 | 0.0351 | 0.1715 | 0.0253 |
| campaign | False | 6367 | 309 | 0.0485 | 0.0548 | 0.2235 | 0.0414 |
| campaign | True | 3214 | 71 | 0.0221 | 0.0250 | 0.1616 | 0.0200 |
| redeemed112 | False | 9076 | 378 | 0.0416 | 0.0468 | 0.2088 | 0.0359 |
| redeemed112 | True | 505 | 2 | 0.0040 | 0.0088 | 0.0344 | 0.0043 |

Sparse means fewer than five completed gaps. Eight events in 18 sparse snapshots versus mean risk .211 suggest underprediction, with too little support for a separate rule. Timing means at least one supported product or category cycle. Campaign means any completed assigned campaign. Just two events among 505 snapshots with a redemption in 112 days make that subgroup particularly fragile. Neither assignment nor redemption represents random treatment. Avoid automated monetary decisions on this evidence.

## Decision and reproducibility

Use the **full random forest** for the proposed top-decile ranking because it led on that criterion among the original candidates, had good Brier performance and remained competitive at both adjacent budgets. Its complexity limits individual explanation. Preserve **RFM logistic** as a transparent fallback where only recency, date count and recorded sales are available. Its AP is lower on average but it is competitive early. No claim of universal superiority or optimal budget. The alert remains useful for monitoring. Preserve partial churn, replenishment, incentive dependency and uncertainty work for separately approved stages.

Run [README](README.md) instructions from the repository root. With Phase 5 matrices present, only notebook 06 is needed for the modelling experiment. Local Python 3.12.14, NumPy 2.6.0, pandas 2.2.3 and scikit-learn 1.8.0 were used. The notebook writes aggregate metrics, a chart, audit values, development scores and five fitted joblib bundles to ignored `data/phase6/`. Each bundle includes training medians, retained columns and fitted estimators, with sigmoid models where supported. These are development snapshots. No deployment or final-period model was fitted.

All 35 tests passed locally, including seven Phase 6 checks for split boundaries, label mutation, deterministic scores, artifact replay, calibration evidence, outreach parity, clustered resampling and the spread correction. Hosted Colab remains unverified. Freeze model, calibration, tie policy and evaluation measures before any separately authorised final analysis.
