# Phase 4 · Regular shoppers and future nonreturn

**Recommend four distinct positive-unit grocery shopping days in the last 112 days, without mandatory spread, and no such purchase during the next 56 days as the positive target.** Call this a 56-day grocery lapse. It is reversible and does not establish permanent departure. Keep a separate 28-day current inactivity flag for monitoring. This definition is proposed for review before feature work.

[Executed notebook](notebooks/04_Churn_Definition.ipynb) · [Snapshot functions](churn.py) · [Tests](test_churn.py)

## Time contract

- At the end of day t, count a household-day once if any Phase 2 grocery line has positive units. Preserve possible free items. Do not reset the grocery clock for fuel alone. First qualifying observation must be on or before t−111. This approximates sufficient exposure without asserting enrolment or continuous visibility.
- Use [t−111,t] for eligibility. Spread requires shopping in at least three of four adjacent 28-day blocks. Current recency is t minus the most recent qualifying date. A current alert is active at recency ≥ T. The personal T uses the ceiling of three times the median completed intervisit gap through t, bounded to 28–90 days. Require five gaps for this estimate. Short histories retain fixed benchmarks.
- Target 1 means zero visits in (t,t+H], target 0 means at least one. A visit on t affects history only. A visit exactly on t+H counts as return. No alert or minimum current recency is required. The snapshot function separates historical calculations from a forward wait field, which is for outcome construction only. Household snapshots remain in memory.
- Early cutoffs 224, 280 and 336 have outcomes ending by 392. Later cutoffs 392, 448 and 504 have outcomes starting after 392 and ending by 560. Historical windows overlap and earlier outcomes can be known history at later decisions. The longest primary outcome windows are adjacent, never overlapping. Six dates sample the same relative weekday. Both periods informed the recommendation and are descriptive.
- Purge a snapshot from a comparison if its entire horizon does not fit its period, even when a return is already visible. Missing follow-up yields a null label. At t=532 only 28 days are observable. The later-return comparison requires 84 days, so it also excludes 336 and 504. It uses overlapping follow-up within periods and is descriptive only.
- Days 561–711 remain reserved. Only release integrity checks cover the full data. Prior audits described the full panel. No reserved purchase outcome was used in this comparison. For later evaluation a day-560 origin can predict days 561–616. A day-616 origin can predict 617–672. A day-672 origin lacks 56 days. Keep the methodology frozen before evaluating and purge any development outcome extending past day 560.

## Who qualifies?

There are 14,942 previously seen household snapshots before eligibility. At day 224, 178 lack sufficient elapsed history, falling to two at day 504. Percentages below describe snapshots. Repeated observations are not independent customers.

| Minimum days | Distinct eligible homes | Eligible rows | Coverage of seen | Positive / returned at 56 | Positive rate | Across dates |
|---|---:|---:|---:|---:|---:|---:|
| 4 | 2,267 | 11,357 | 76.0% | 475 / 10,882 | 4.18% | 3.39–5.35% |
| 4 spread | 2,205 | 10,693 | 71.6% | 350 / 10,343 | 3.27% | 2.68–4.13% |
| 8 | 1,916 | 8,747 | 58.5% | 159 / 8,588 | 1.82% | 0.91–3.29% |
| 8 spread | 1,904 | 8,670 | 58.0% | 144 / 8,526 | 1.66% | 0.84–2.96% |

Four days allow roughly monthly shoppers and retain 414 distinct households with at least one positive. The early period has 257 positives in 5,574 rows (4.61%), the later period 218 in 5,783 (3.77%). Allow for calendar variation. Requiring eight days loses 316 positives. Spread removes clustered trips but also mechanically rules out a 56-day current gap because three occupied blocks require activity in the latest two. Keep four spread and eight days as stricter sensitivity cohorts.

## Why 56 days?

| Future window | Positive | Returned | Positive rate | Subsequently back in another 28 days, common dates |
|---|---:|---:|---:|---:|
| 28 | 1,114 | 10,243 | 9.81% | 400/722 (55.40%) |
| 42 | 704 | 10,653 | 6.20% | 221/466 (47.42%) |
| 56 | 475 | 10,882 | 4.18% | 138/322 (42.86%) |

The last column uses 7,501 starts with complete extended follow-up. The longer window covers two four-week cycles and selects fewer quickly reversing absences while retaining 64–95 positives per date. Its disadvantages are delayed confirmation and class imbalance. Retain 42 days for faster feedback and 28 as a short-lapse comparison. There is no observed cost function to identify an economically optimal horizon.

## Alert timing

Compare all rules on the same 11,310 eligible rows with adequate gap history (461 future lapses). In contrast with Phase 3 spell crossings these are current states on scheduled dates. Return is observed within 56 days after the snapshot. Alert rates vary across cutoffs.

| Alert | Active | Rate range | Future lapses flagged | Return among alerts | Lapses still ahead | Median days to alert |
|---|---:|---:|---:|---:|---:|---:|
| 28 | 808 | 6.55–7.68% | 162 (35.14%) | 79.95% | 299 | 19 |
| 42 | 364 | 2.49–3.73% | 91 (19.74%) | 75.00% | 370 | 30 |
| 56 | 167 | 0.95–1.95% | 55 (11.93%) | 67.07% | 406 | 41 |
| Personal | 596 | 4.78–5.95% | 121 (26.25%) | 79.70% | 340 | 24 |

Lead is T minus recency among eventual positives still below T at the snapshot, assuming continued absence and a frozen threshold. For 35 personal cases crossing lies beyond 56 days and is hypothetical. This is potential advance notice relative to waiting for a daily alert, not measured intervention effectiveness. Longer thresholds imply later alerts. The personal floor binds or equals the rule in 8,827 cases. It reduces alert volume by 212 but flags 41 fewer lapses than 28 days with similar observed return. Retain it as a workload alternative. Across all 11,357 rows the fixed 28-day flag reaches 170 of 475 positives. The other 305 show why a forward-looking target matters. Existing campaigns may influence returns. No flag warrants an automatic incentive.

## Scope and limitations

Positive grocery sales and joint positive units and sales give identical memberships and labels here. Adding selected candy and baby food categories adds 68 eligible rows, changes 15 common labels and yields 472/11,425 positives. All positive-unit store activity adds 381, changes 72 and yields 463/11,738. Retain the grocery focus. Observed nonreturn cannot distinguish missing observation, seasonal gaps or other stores. Recheck sparse cohorts, within-household dependence and threshold stability before deployment. Never use future waiting times, future boundaries, full-panel diagnostics or later marketing activity as predictors.

All five notebook code cells ran on the verified archive and existing tables. All 20 tests passed, including six Phase 4 checks. Hosted Colab was not exercised. No predictive feature set, model or intervention policy was built.
