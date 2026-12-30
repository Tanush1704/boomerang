# Phase 7 · Category absence while grocery shopping continues

**Decision for review.** Use regularised logistic regression to rank established household–category pairs. Keep continuous category recency as the simple comparison and the category forest as a probability sensitivity. The logistic model identified **4,980 partial lapses in 13,562 review slots**, 638 more than recency at identical capacity. Most selected categories returned. A flag warrants review, and cannot establish lost loyalty, competitor switching or the value of an offer.

[Executed notebook and full fold results](notebooks/07_Partial_Churn.ipynb) · [Implementation](partial_churn.py) · [Tests](test_partial_churn.py) · [Reproduction](README.md)

## Objective and boundaries

An established customer may stop buying from one department–commodity combination while continuing other grocery purchases. This study asks whether that pattern can be anticipated and how often it reverses. It preserves Phase 4 eligibility and Phase 6 household forecasts. The household primary remains Random Forest, RFM logistic is the fallback and the forest without marketing features is a sensitivity. Phase 7 model choice concerns a different, category-level question.

All results are for development and model selection. Days 561–711 remain locked. The category module reads only positive-unit grocery lines from days 1–560. A visit can include zero-sales items. Count distinct study days, combine baskets within day and preserve recorded sales. Unknown category keys cannot establish a named category history. They still count toward grocery activity. No product-level attrition or causal claim follows from absence.

## Methodology

### Decision time and retrospective confirmation

At each close of day t in 224, 280, 336, 392, 448 and 504 require the first positive-unit grocery observation by t−111 and at least four grocery dates in [t−111,t]. Score categories using only history through t. A pair is one household, department, commodity and date. Category and household identifiers align records only.

For the following (t,t+56] window, including the last day, assign three mutually exclusive outcomes.

1. Category visit → return, conditional label 0.
2. Other grocery visit but no focal category visit → partial lapse, conditional label 1.
3. No grocery visit → complete grocery lapse, undefined conditional label.

Training uses mature records with known conditional labels. Thus the score estimates category absence **given** a grocery return. At decision time grocery return is unknown. Every eligible pair competes for review before future activity is observed. Complete lapses occupy capacity and earn no partial-lapse hit. The score is neither a joint probability nor a probability of responding to treatment.

### Establishing category history

Six-date pooled counts. Days refer to category dates in the latest 112 days. Snapshots count distinct household dates represented. Whole counts complete grocery lapses at pair grain. Lapse is conditional on grocery return. Gap is the median of pair median completed gaps in days. Loyalty is median category days divided by grocery days at pair level. Back is the fraction returning to the category among continued shoppers with category recency ≥28.

| Rule | pairs | homes | snapshots | whole | lapse | gap | loyalty | back |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 days | 322465 | 2266 | 11274 | 5351 | 0.3349 | 24.0000 | 0.1739 | 0.5464 |
| 3 days | 198817 | 2207 | 10673 | 2346 | 0.2289 | 18.5000 | 0.2174 | 0.6513 |
| 4 days | 130689 | 2079 | 9622 | 1189 | 0.1596 | 15.0000 | 0.2593 | 0.7207 |
| 6 days | 63630 | 1736 | 7580 | 380 | 0.0807 | 11.0000 | 0.3214 | 0.7806 |
| established | 151340 | 2069 | 9940 | 1459 | 0.1755 | 16.0000 | 0.2353 | 0.7119 |
| regular | 92110 | 1822 | 8652 | 773 | 0.1336 | 15.0000 | 0.2564 | 0.7479 |

Two days permit only one completed interval. The six-day rule selects frequent purchases with short gaps and discards most pairs. **Established** requires at least three days in 112, five completed intervals over available history and ≥56 days between first and latest category visits. It represents 2,069 households and 9,940 of 11,357 household snapshots. Median gap is 16 days, median interval CV .792 and median purchase-day sales CV .484. These evidence thresholds are pragmatic development choices. Earlier dates and later validation dates contributed to this descriptive comparison.

**Regular** adds gap CV ≤1 and median gap ≤28 days, so at least two typical intervals fit a 56-day horizon. It removes 59,230 established pairs. Its lower event rate and higher return after inactivity show how much candidate selection changes the task. Keep established for comparison and separately test caution rules. Even in that cohort, 71.2% of 28-day alerts among continued shoppers return within 56 days.

### Predictors and alternatives

Compare recent [t−55,t] with preceding [t−111,t−56] category days, sales and share of household grocery sales. A zero spending denominator yields missing share. Use completed-gap median, CV, maximum gap, elapsed time, elapsed/median, span, gap count, category days, occupied 28-day blocks, category-day sales CV, loyalty, grocery recency, grocery days and their change. The seasonal proxy counts dates in [t−363,t−308], the corresponding future window shifted back 364 days, only if category observation reaches that far. There is at most one comparable year. Such an absence could reflect seasonal behaviour or ordinary infrequency.

- Fixed28 and Fixed42 compare elapsed category days to those limits. Personal uses ceiling of three median gaps bounded to 28–90. Recency and Relative rank continuously by elapsed days and elapsed/median, with diagnostic thresholds 28 days and three intervals.
- Frequency, Sales and Share flag strict decreases. Missing share gives no decline evidence. Combined adds one point for either inactivity alert (28 or personal), one for frequency decline and one each for sales and share decline **only when frequency declines**. Threshold two. A lower price or a changed basket mix alone cannot trigger that rule.
- Logistic uses L2, C=.1, up to 1,000 iterations. Forest uses 80 trees, depth ≤12, minimum 40 training rows per leaf, default square-root feature sampling and seed 42. Each fold drops training-empty fields, imputes training medians, adds missing flags and standardises using training data. No resampling, tuning, target encoding or post-hoc recalibration. Inputs are rounded to eight decimals and forest prediction sums trees in fixed order.

### Chronology, capacity and calibration

Train only on origins with t+56 ≤ validation date. Day 224 supplies initial training only. The five scored dates contain 135,644 candidates, 1,198 whole lapses and 24,146 partial lapses among 134,446 continued-shopping pairs. AP (average precision), ROC area, threshold precision, recall and probability metrics use this conditional population. A threshold of .5 is diagnostic for models. With no flags precision is undefined and omitted from its mean. Forest flagged nothing on the first four dates at .5, so its threshold precision represents only day 504. Binary rules have no probability metrics.

Each method gets floor(eligible pairs × capacity) slots per origin at 5%, 10% and 20%. One slot is one pair and households can repeat. Seed 42 breaks ties on sorted keys and fills unused binary-rule capacity from the next tier. P10 divides hits by **all** allocated slots. R10 divides hits by all observed partial lapses. Neither metric uses future activity to allocate slots. No household contact budget or incentive recommendation has been implemented.

## Results

![Category discrimination, capture at matched capacity and conditional calibration](phase7_comparison.png)

**Equal-date means.** Precision and recall use the diagnostic thresholds. P and R with suffixes use percentage capacity.

| method | AP | ROC | precision | recall | P5 | R5 | P10 | R10 | P20 | R20 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Combined | 0.2165 | 0.5724 | 0.2104 | 0.4760 | 0.2947 | 0.0843 | 0.2896 | 0.1657 | 0.2507 | 0.2860 |
| Fixed28 | 0.2147 | 0.5811 | 0.2842 | 0.3520 | 0.2772 | 0.0790 | 0.2801 | 0.1604 | 0.2776 | 0.3181 |
| Fixed42 | 0.2049 | 0.5528 | 0.3230 | 0.1914 | 0.3174 | 0.0906 | 0.3141 | 0.1797 | 0.2410 | 0.2753 |
| Forest | 0.3196 | 0.7192 | 0.5385 | 0.0007 | 0.3766 | 0.1074 | 0.3579 | 0.2038 | 0.3303 | 0.3762 |
| Frequency | 0.1911 | 0.5421 | 0.2056 | 0.4940 | 0.2054 | 0.0587 | 0.2030 | 0.1156 | 0.2015 | 0.2299 |
| Logistic | 0.3225 | 0.7212 | 0.4579 | 0.0176 | 0.3844 | 0.1102 | 0.3614 | 0.2063 | 0.3337 | 0.3807 |
| Personal | 0.1918 | 0.5310 | 0.2971 | 0.1244 | 0.2915 | 0.0836 | 0.2565 | 0.1478 | 0.2101 | 0.2413 |
| Recency | 0.2631 | 0.6226 | 0.2842 | 0.3520 | 0.3465 | 0.0994 | 0.3158 | 0.1806 | 0.2830 | 0.3237 |
| Relative | 0.2216 | 0.5558 | 0.2743 | 0.1314 | 0.2911 | 0.0837 | 0.2588 | 0.1486 | 0.2311 | 0.2649 |
| Sales | 0.1872 | 0.5321 | 0.1955 | 0.5533 | 0.1929 | 0.0550 | 0.1938 | 0.1106 | 0.1915 | 0.2187 |
| Share | 0.1832 | 0.5201 | 0.1885 | 0.5401 | 0.1883 | 0.0536 | 0.1893 | 0.1081 | 0.1859 | 0.2119 |

**Pooled counts and ratios.** Sum over dates before division. Later dates have more candidates. Whole10 is the competing outcome among selected pairs.

| method | slots10 | hits10 | whole10 | P10 | R10 |
| --- | --- | --- | --- | --- | --- |
| Combined | 13562 | 3981 | 185 | 0.2935 | 0.1649 |
| Fixed28 | 13562 | 3848 | 265 | 0.2837 | 0.1594 |
| Fixed42 | 13562 | 4317 | 396 | 0.3183 | 0.1788 |
| Forest | 13562 | 4936 | 436 | 0.3640 | 0.2044 |
| Frequency | 13562 | 2800 | 178 | 0.2065 | 0.1160 |
| Logistic | 13562 | 4980 | 431 | 0.3672 | 0.2062 |
| Personal | 13562 | 3505 | 357 | 0.2584 | 0.1452 |
| Recency | 13562 | 4342 | 405 | 0.3202 | 0.1798 |
| Relative | 13562 | 3547 | 371 | 0.2615 | 0.1469 |
| Sales | 13562 | 2669 | 161 | 0.1968 | 0.1105 |
| Share | 13562 | 2606 | 115 | 0.1922 | 0.1079 |

**Chronological logistic results.** AP rises alongside conditional prevalence, from 14.2% at 280 to 20.7% at 504. ROC area stays near .72. Growing cohort support, calendar effects and changing base rates could all contribute. The executed notebook contains all methods at each date.

| cut | candidates | active | cases | AP | ROC | P10 | R10 | Brier | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 280 | 21746 | 21430 | 3052 | 0.2661 | 0.7119 | 0.2810 | 0.2002 | 0.1144 | 0.0095 |
| 336 | 25584 | 25449 | 4058 | 0.2945 | 0.7226 | 0.3374 | 0.2127 | 0.1240 | 0.0215 |
| 392 | 28056 | 27860 | 4832 | 0.3236 | 0.7251 | 0.3654 | 0.2121 | 0.1315 | 0.0252 |
| 448 | 29752 | 29483 | 5937 | 0.3560 | 0.7234 | 0.4000 | 0.2004 | 0.1475 | 0.0412 |
| 504 | 30506 | 30224 | 6267 | 0.3723 | 0.7229 | 0.4233 | 0.2060 | 0.1487 | 0.0221 |

A binary personalised clock misses many cases. Continuous recency does better than fixed flags. Declining expenditure alone has weak discrimination. Among 10,620 pairs with declining sales and unchanged frequency, the conditional lapse rate is 14.8%. The combined score adds little. Many ordinary fluctuations recover. At diagnostic threshold .5 the logistic model detects only about 1.8% of cases on average.

**Probability quality.** Conditional Brier, log loss and expected calibration error (ECE) use raw out-of-time probabilities. ECE weights absolute observed versus predicted gaps by frequency in Phase 6 bins with edges 0, .01, .02, .04, .08, .16, .32, .64, 1. See pooled reliability counts in the notebook.

| method | Brier | loss | ECE |
| --- | --- | --- | --- |
| Forest | 0.1330 | 0.4188 | 0.0185 |
| Logistic | 0.1332 | 0.4201 | 0.0239 |

The category forest has slightly better probability losses. The high logistic tail overpredicts. Prefer logistic for interpretable ranking and its small capacity advantage. Do not take extreme scores literally.

**Dependence.** Resample households 1,000 times with seed 42, carrying all their dates and categories together. The following pooled 95% percentile intervals hold models and review lists fixed. Delta is recall minus logistic recall. They exclude model fitting, calendar shocks and selection uncertainty.

| method | P_low | P_high | R_low | R_high | vs_log_low | vs_log_high |
| --- | --- | --- | --- | --- | --- | --- |
| Recency | 0.3088 | 0.3316 | 0.1727 | 0.1864 | -0.0338 | -0.0192 |
| Relative | 0.2491 | 0.2736 | 0.1384 | 0.1545 | -0.0693 | -0.0503 |
| Fixed28 | 0.2732 | 0.2943 | 0.1543 | 0.1647 | -0.0540 | -0.0395 |
| Fixed42 | 0.3067 | 0.3294 | 0.1719 | 0.1853 | -0.0350 | -0.0201 |
| Personal | 0.2465 | 0.2700 | 0.1384 | 0.1520 | -0.0700 | -0.0526 |
| Frequency | 0.1975 | 0.2158 | 0.1117 | 0.1202 | -0.0981 | -0.0827 |
| Sales | 0.1881 | 0.2063 | 0.1065 | 0.1147 | -0.1033 | -0.0880 |
| Share | 0.1837 | 0.2015 | 0.1038 | 0.1121 | -0.1056 | -0.0910 |
| Combined | 0.2839 | 0.3041 | 0.1596 | 0.1701 | -0.0489 | -0.0339 |
| Logistic | 0.3564 | 0.3782 | 0.1996 | 0.2127 | 0.0000 | 0.0000 |
| Forest | 0.3526 | 0.3750 | 0.1979 | 0.2111 | -0.0062 | 0.0029 |

The logistic advantage over recency is meaningful on these development dates. The paired forest difference includes zero. Category-rich households contribute more pairs. A one-contact-per-household objective would require separate validation.

## Interpretation and abstention

Of 13,562 logistic selections, **8,151 returned to the category**, 431 had no grocery visit at all and 4,980 continued shopping without the category. Among confirmed partial lapses through origin 448, the following **additional** 56 days give the table below. No renewed category eligibility is required. Whole means no subsequent grocery visit and remains in the rate denominator. Day 504 lacks this extra follow-up and is excluded.

| selected | pairs | back | rate | whole |
| --- | --- | --- | --- | --- |
| False | 14190 | 8382 | 0.5907 | 270 |
| True | 3689 | 1697 | 0.4600 | 103 |

Even a confirmed lapse can reverse. This is a descriptive comparison of selected and unselected histories.

### Confidence and household states

Restrict a category warning to a selected pair with CV ≤1, median gap ≤28, at least two recent grocery dates and no observed zero in the prior-year proxy. An unavailable prior year remains unknown. These conservative screening choices are exploratory. They suppress rather than refill flagged slots. The uncertainty diagnostics in the notebook include both sides of each filter.

- Only 2,539 of 13,562 selected pairs pass. Their partial-lapse rate of 36.1% is slightly below 36.7% overall. This abstention policy does **not** improve precision. It limits the interpretation of weak evidence at substantial cost to coverage.
- Among selected pairs with fewer than two recent grocery dates, 30.9% became whole lapses versus 1.9% otherwise. Falling grocery frequency also coincides with more whole lapses. Interpret these as possible broader withdrawal.
- For 7,690 validation pairs with observed prior-year absence, conditional lapse prevalence is 28.6%. One aligned historical block cannot distinguish seasonal recurrence from noise. Irregular or slow purchases may have long ordinary waits. A category can also hide substitutions between infrequently bought products. No product-level inference is made.

Apply the following priority to 9,581 household snapshots, including households without eligible categories. A supported warning is a top-decile pair that passes the caution screen. Stable means no such warning among supported pairs. It does not guarantee future activity.

| Priority | State | Rule | Snapshots |
|---|---|---|---:|
| 1 | Elevated overall risk | Top decile of the existing out-of-time Phase 6 forest by date | 956 |
| 2 | Insufficient | No supported category | 1,609 |
| 3 | Multiple | At least two supported warnings | 462 |
| 4 | Sustained | One warning, already absent ≥56 days and ≥3 median intervals | 494 |
| 5 | Potential | One other supported warning | 553 |
| 6 | Stable | Supported history without a warning | 5,507 |

Sustained describes the **observed history**. None of the states requires knowledge of the future. The overall-risk overlay is used only for household interpretation, never as a category feature.

### Anonymised examples from actual validation snapshots

One illustration per state, prioritising supported warnings then supported histories, highest score except lowest for stable. Selection precedes follow-up lookup. Prior and recent are category dates in successive 56-day windows. G is recent grocery dates. All labels and scores refer to the displayed category. A multiple state shows one of its warnings.

| state | cut | cat | prior | recent | recency | typical | G | score | follow_up |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Insufficient | 504 | WATER - CARBONATED/FLVRD DRINK | 3.0000 | 0.0000 | 74.0000 | 1.0000 | 6.0000 | 0.9385 | Category return |
| Multiple | 280 | SOFT DRINKS | 7.0000 | 0.0000 | 94.0000 | 2.0000 | 2.0000 | 0.7992 | Whole lapse |
| Overall risk | 280 | FLUID MILK PRODUCTS | 3.0000 | 0.0000 | 93.0000 | 8.0000 | 2.0000 | 0.7147 | Category return |
| Potential | 504 | FROZEN MEAT | 3.0000 | 0.0000 | 73.0000 | 28.0000 | 15.0000 | 0.4878 | Category return |
| Stable | 448 | DOMESTIC WINE | 42.0000 | 37.0000 | 0.0000 | 1.0000 | 39.0000 | 0.0000 | Category return |
| Sustained | 448 | BAKING NEEDS | 4.0000 | 0.0000 | 91.0000 | 3.0000 | 37.0000 | 0.6491 | Category lapse |

The baking-needs example illustrates why a future reviewer might investigate a category while grocery shopping remains frequent. Frozen meat returned despite a long gap. The water example illustrates abstention despite high model risk. Soft drinks show how a category alert can precede complete grocery absence. These examples cannot identify causes or justify specific discounts.

### Does category withdrawal precede household lapse?

For origins 280–448, restrict to established-pair households with observed grocery return in the first window. Collapse to household-date. Flagged means any supported logistic warning, before overall-risk priority. Confirmed means at least one such category was absent in that window. Join the unchanged Phase 5 label at t+56 to measure grocery lapse in (t+56,t+112]. Size is the original group, count is the number still Phase 4 eligible, sum is subsequent whole lapses. No missing outcome is treated as a return.

| flagged | confirmed | size | count | sum | mean |
| --- | --- | --- | --- | --- | --- |
| False | False | 5144 | 5017 | 120.0000 | 0.0239 |
| True | False | 781 | 778 | 8.0000 | 0.0103 |
| True | True | 636 | 632 | 13.0000 | 0.0206 |

Confirmed warnings precede more subsequent lapses than warnings followed by category return (2.06% versus 1.03%), but fewer than the unflagged group (2.39%). Only 13 and 8 events support the first comparison. This does **not** establish a general progression to household churn. Differences in underlying activity, eligibility attrition and repeated households limit interpretation. No causal effect is estimated.

## Decision and reproduction

Use the category logistic score for prioritisation, continuous recency as a low-cost baseline, and the caution flags to communicate ambiguity. The next review should consider the large coverage cost of hard abstention. No incentive, budget allocation or replenishment system is implemented.

Run [notebook 07](notebooks/07_Partial_Churn.ipynb) with the existing Phase 2 lines, Phase 5 development labels and Phase 6 development scores. Python 3.12, the repository pins and an ordinary CPU suffice. Aggregate outputs are embedded. Local pair scores and tables remain in ignored data/phase7. All 42 tests passed locally, including seven new boundary, isolation, support, alignment and capacity checks. Hosted Colab remains unverified.
