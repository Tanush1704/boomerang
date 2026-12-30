# Boomerang · Customer churn prediction and personalised retention

**Final academic report** · [Submission notebook](notebooks/12_Boomerang.ipynb) · [Registered protocol](FINAL_PROTOCOL.md) · [Machine-readable results](FINAL_RESULTS.json)

## Abstract

A grocery retailer can observe absence but rarely knows whether a customer has permanently left. This study evaluates a specific prediction task and a separate decision problem. With 391 review places across 3,918 eligible household dates, a random forest identified 82 of 164 subsequent eight-week lapses. A logistic model using recency, frequency and monetary value (RFM) identified 74. The paired recall difference was **+4.88 percentage points**, with a household-bootstrap 95% interval from **−1.28 to +12.03**. The result leaves open whether the extra modelling complexity improves review yield. Secondary category, replenishment and recovery predictions outperformed their simple comparators on the registered measures. Historical purchasing cannot establish which intervention would have changed a decision.

![Held-out predictive performance, policy coverage and hypothetical liabilities](phase12_results.png)

*Figure 1.* Top panels show observed predictive performance. Lower left compares the share of all decisions proposed for contact or abstention with the share returning within 14 days among proposed contacts with a visit within 56 days. Lower right shows scenario amounts. The units and denominators differ across panels.

## 1 · Research questions

The [original assignment](PROJECT_SPEC.md) asks for a defensible regular-customer cohort and churn probability, then personalised retention recommendations with a business rationale. We ask whether a richer model finds more subsequent lapses than RFM at the same review capacity. We also ask which category or item might warrant attention, how a recent return changes monitoring, and how limited resources affect a list of candidates. We treat the predictive, behavioural and financial questions separately.

## 2 · Data, exploration and measurement

The supplied dunnhumby Complete Journey archive comprises eight CSV sources spanning transactions, products, demographics, campaigns, assignments, coupon eligibility, redemptions and promotions. The verified release contains 2,595,732 transaction lines and 276,484 baskets. Preparation validates keys, preserves signed financial fields, aggregates duplicate promotion records before joining and exports 13 tables. Those release totals describe file integrity. Behavioural development uses only days 1–560.

A qualifying visit is a distinct household date with at least one positive-unit grocery line. A zero-sales item can count. Fuel-only purchases cannot reset inactivity. Food-shopping histories cover 2,497 households and 154,339 visit dates in development. The median completed gap was four days and the 90th percentile was 15. A gap over 28 days occurred in 3.97% of completed intervals. Completed gaps omit unresolved endings. The 28-day flag is therefore useful for monitoring but can misclassify a temporary pause.

Require at least four qualifying dates in [t−111,t] and a first visit by t−111. Requiring eight dates spread across at least three 28-day blocks would have reduced 11,357 development observations and 475 positives to 8,670 and 144. That restriction would change both the population and the question. We retain four visits and define the primary outcome as no grocery visit on any day from t+1 through t+56. A visit exactly on day 56 is a return. Shopping outside the panel is unknown.

## 3 · Methods and evaluation integrity

The final protocol, trained artifact digest, cutoffs, feature order, model code, metrics and policy configuration were committed and pushed at [5a98459](https://github.com/Tanush1704/boomerang/commit/5a98459e7188f64d20d394f62c96b3e0b2233ecb) before reserved behavioural access. The two origins predict days 561–616 and 617–672. The final 39 days cannot support another complete snapshot on the established schedule. They contribute to eligible recovery follow-up through day 711.

* **Training.** Six anchors from 224 through 504 spaced 56 days apart supplied 11,357 household observations from 2,267 households. Five expanding validation folds supported selection. Only mature labels entered each fold. All final estimators use development data exclusively. They are fixed across both origins. Day 616 uses observed history through that day, including the previous follow-up as history. Neither evaluation window updates model parameters.
* **Features.** The 57 raw household predictors include 28-, 56- and 112-day frequency, sales, recency, basket, adjustment and change summaries, historical gaps, category breadth and concentration, timing support, redemptions and completed campaigns. Household IDs are keys. The development-only transform drops unavailable or constant fields, fits medians and keeps distinct missing flags. RFM uses three 112-day variables with scaling. The forest averages 200 trees with a minimum of 15 rows per leaf.
* **Selection.** Fold-mean development recall at 10% was 49.04% for the forest, 45.94% for RFM, 45.87% for full logistic regression, 46.13% for boosting and 40.00% for the inactivity alert. Dropping marketing inputs slightly improved AP but reduced recall to 48.66%. Timing and adjustment fields lacked a consistent advantage. Chronological calibration used earlier mature out-of-time scores where supported. The registered primary ranking and integrated policy use the uncalibrated forest. No post-test calibration was fitted.
* **Leakage controls.** Separate routines create history and outcomes. Historical filters precede gap and timing computation. Only information available through each cutoff can enter a decision. Predictions and allocations for both origins and dated recovery scores were saved and hashed before outcome measurement. The evaluation rechecked the files afterwards. No use of a household's future activity to rank, no pricing from future sales and no model multipliers for treatment response.
* **Uncertainty.** Sample households with replacement 1,000 times, seed 42. Keep all dates and categories for the sampled household together, pair comparator outcomes and recompute the pooled ratios with queues fixed. Intervals are percentile intervals conditional on the models, observed dates and queues. They omit new training samples, contact competition under reranking and calendar shocks. Only household recall versus RFM is confirmatory. Secondary intervals do not adjust for multiple comparisons.

## 4 · Predictive results

### 4.1 Household and category review

In the following tables AP is average precision and ROC is area under the ROC curve. Rate is observed prevalence. Brier is mean squared probability error. ECE uses the fixed development probability bins. A dash means inapplicable. Queue precision uses every selected slot. The alert and recency are rules or ranking scores. Ties use the frozen seeded ordering.

| task | cut | method | candidates | n | events | slots | hits | precision | recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Household | 560 | Forest | 1963 | 1963 | 80 | 196 | 40 | 0.2041 | 0.5000 |
| Household | 560 | RFM | 1963 | 1963 | 80 | 196 | 35 | 0.1786 | 0.4375 |
| Household | 560 | Alert | 1963 | 1963 | 80 | 196 | 35 | 0.1786 | 0.4375 |
| Partial | 560 | Logistic | 30305 | 29944 | 6180 | 3030 | 1335 | 0.4406 | 0.2160 |
| Partial | 560 | Recency | 30305 | 29944 | 6180 | 3030 | 1179 | 0.3891 | 0.1908 |
| Household | 616 | Forest | 1955 | 1955 | 84 | 195 | 42 | 0.2154 | 0.5000 |
| Household | 616 | RFM | 1955 | 1955 | 84 | 195 | 39 | 0.2000 | 0.4643 |
| Household | 616 | Alert | 1955 | 1955 | 84 | 195 | 27 | 0.1385 | 0.3214 |
| Partial | 616 | Logistic | 31004 | 30661 | 5999 | 3100 | 1341 | 0.4326 | 0.2235 |
| Partial | 616 | Recency | 31004 | 30661 | 5999 | 3100 | 1091 | 0.3519 | 0.1819 |

| task | cut | method | rate | mean | AP | ROC | Brier | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Household | 560 | Forest | 0.0408 | 0.0459 | 0.2563 | 0.8450 | 0.0350 | 0.0117 |
| Household | 560 | RFM | 0.0408 | 0.0426 | 0.1968 | 0.8233 | 0.0359 | 0.0054 |
| Household | 560 | Alert | 0.0408 | — | 0.1163 | 0.6845 | — | — |
| Partial | 560 | Logistic | 0.2064 | 0.1938 | 0.3947 | 0.7361 | 0.1455 | 0.0133 |
| Partial | 560 | Recency | 0.2064 | — | 0.3206 | 0.6379 | — | — |
| Household | 616 | Forest | 0.0430 | 0.0449 | 0.2446 | 0.8673 | 0.0362 | 0.0047 |
| Household | 616 | RFM | 0.0430 | 0.0412 | 0.2040 | 0.8451 | 0.0377 | 0.0145 |
| Household | 616 | Alert | 0.0430 | — | 0.0906 | 0.6264 | — | — |
| Partial | 616 | Logistic | 0.1957 | 0.1924 | 0.3822 | 0.7409 | 0.1397 | 0.0094 |
| Partial | 616 | Recency | 0.1957 | — | 0.2862 | 0.6172 | — | — |

Across 2,071 households, the forest found half the lapses at each date. Pooled precision was 82/391 (20.97%), versus prevalence 164/3,918 (4.19%). Of the flagged decisions, 309 still returned. A high rank alone is weak evidence for paying someone to return. The forest found eight more lapses than RFM and twenty more than the 28-day alert. The primary interval crosses zero. RFM remains a defensible fallback.

**A · Partial churn.** An established department–commodity pair requires three dates in 112 days, five historical gaps and 56 days of span. Regularised logistic regression uses recency, cadence, loyalty, category share, change and grocery context. Rank all pairs first. Of 61,309 pairs, 704 coincided with complete household lapse. The remaining 60,605 pairs supplied 12,179 conditional absences. At 6,130 review slots the model found 2,676 versus 2,270 for continuous recency. A category absence is a signal to review assortment or timing. It does not identify a competitor switch.

### 4.2 Replenishment

**B · Repeat timing.** Each recent named product or category forms a candidate. Models use log-transformed historical timing, dispersion, calendar, quantity and support variables. One prediction per candidate and horizon is trained by standardised logistic regression. The comparator ranks by distinct historical purchase dates. Precision below is the fraction of one top choice per eligible household date bought in time. AP and Brier use the much larger candidate pool. A single recommendation cannot capture all repeat purchases.

| task | cut | method | n | events | AP | Brier | slots | hits | precision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| product7 | 560 | logistic7 | 263574 | 9591 | 0.2106 | 0.0318 | 1963 | 557 | 0.2837 |
| product7 | 560 | freq | 263574 | 9591 | 0.1725 | — | 1963 | 529 | 0.2695 |
| product14 | 560 | logistic14 | 263574 | 16151 | 0.3089 | 0.0496 | 1963 | 819 | 0.4172 |
| product14 | 560 | freq | 263574 | 16151 | 0.2418 | — | 1963 | 778 | 0.3963 |
| product28 | 560 | logistic28 | 263574 | 26583 | 0.4028 | 0.0753 | 1963 | 1056 | 0.5380 |
| product28 | 560 | freq | 263574 | 26583 | 0.3038 | — | 1963 | 996 | 0.5074 |
| category7 | 560 | logistic7 | 101597 | 13622 | 0.3783 | 0.1005 | 1963 | 846 | 0.4310 |
| category7 | 560 | freq | 101597 | 13622 | 0.3441 | — | 1963 | 831 | 0.4233 |
| category14 | 560 | logistic14 | 101597 | 22082 | 0.5226 | 0.1393 | 1963 | 1145 | 0.5833 |
| category14 | 560 | freq | 101597 | 22082 | 0.4704 | — | 1963 | 1119 | 0.5700 |
| category28 | 560 | logistic28 | 101597 | 34218 | 0.6604 | 0.1761 | 1963 | 1425 | 0.7259 |
| category28 | 560 | freq | 101597 | 34218 | 0.5908 | — | 1963 | 1390 | 0.7081 |
| product7 | 616 | logistic7 | 265582 | 9847 | 0.2299 | 0.0319 | 1955 | 570 | 0.2916 |
| product7 | 616 | freq | 265582 | 9847 | 0.1928 | — | 1955 | 537 | 0.2747 |
| product14 | 616 | logistic14 | 265582 | 17214 | 0.3197 | 0.0519 | 1955 | 816 | 0.4174 |
| product14 | 616 | freq | 265582 | 17214 | 0.2578 | — | 1955 | 772 | 0.3949 |
| product28 | 616 | logistic28 | 265582 | 28049 | 0.4121 | 0.0778 | 1955 | 1082 | 0.5535 |
| product28 | 616 | freq | 265582 | 28049 | 0.3171 | — | 1955 | 1014 | 0.5187 |
| category7 | 616 | logistic7 | 101831 | 13228 | 0.3943 | 0.0962 | 1955 | 803 | 0.4107 |
| category7 | 616 | freq | 101831 | 13228 | 0.3606 | — | 1955 | 786 | 0.4020 |
| category14 | 616 | logistic14 | 101831 | 22576 | 0.5402 | 0.1393 | 1955 | 1150 | 0.5882 |
| category14 | 616 | freq | 101831 | 22576 | 0.4912 | — | 1955 | 1108 | 0.5668 |
| category28 | 616 | logistic28 | 101831 | 35272 | 0.6717 | 0.1774 | 1955 | 1420 | 0.7263 |
| category28 | 616 | freq | 101831 | 35272 | 0.6076 | — | 1955 | 1359 | 0.6951 |

At 14 days the models matched 1,635 exact repeats versus 1,550 for frequency, and 2,295 category repeats versus 2,227. Each comparison has 3,918 slots. Category matching covers a broader event. The 58.58% category result does not imply that replacing a well-supported product with a category is preferable. The operational hierarchy retains exact products first, category fallback second and excludes broad pooled evidence from personalised timing contact.

### 4.3 Sustainable recovery

**C · Observed reliance and recovery.** A return after at least 28 fully absent days opens an episode. Continued purchasing means at least one visit in each of the following 28-day blocks. The history model uses prior cadence, activity, past lapses, recorded value, variety and return-day line count. Of 1,238 returns on days 561–655 across 982 households, 637 met the definition. The history model's mean probability exceeded observed prevalence by about 2.9 points. Better Brier performance than frequency alone does not remove this calibration concern.

| cut | method | n | events | rate | mean | AP | ROC | Brier | ECE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 561–655 | recovery | 1238 | 637 | 0.5145 | 0.5436 | 0.6995 | 0.6934 | 0.2229 | 0.0291 |
| 561–655 | Frequency | 1238 | 637 | 0.5145 | 0.5370 | 0.6683 | 0.6707 | 0.2309 | 0.0610 |

Completed assignments, possible promotion exposure, redemption and recorded adjustments describe different events. In development all 295 fully followed redeemed assignments had later adjustments. Adding adjustment history worsened recovery probability accuracy. We therefore retain the descriptive share of adjusted lines as policy context only. No causal claim about reliance or withdrawal follows.

### 4.4 Household-block intervals

Differences are model minus baseline. Negative favours the recovery model on Brier score. The lower six rows are policy fractions. Category top one covers the full ranked population. Category contact covers the far smaller selected fallback group. Both were labelled category in the raw export and are distinguished here by denominator.

| metric | estimate | low | high | delta | dlo | dhi |
| --- | --- | --- | --- | --- | --- | --- |
| Household | 0.5000 | 0.4236 | 0.5769 | 0.0488 | -0.0128 | 0.1203 |
| Partial | 0.2197 | 0.2098 | 0.2295 | 0.0333 | 0.0227 | 0.0440 |
| product | 0.4173 | 0.3985 | 0.4344 | 0.0217 | 0.0120 | 0.0323 |
| Category top one | 0.5858 | 0.5674 | 0.6033 | 0.0174 | 0.0084 | 0.0254 |
| Recovery Brier | 0.2229 | 0.2141 | 0.2310 | -0.0081 | -0.0122 | -0.0042 |
| contact | 0.1626 | 0.1504 | 0.1757 | — | — | — |
| abstain | 0.2361 | 0.2208 | 0.2507 | — | — | — |
| quick | 0.8734 | 0.8450 | 0.8983 | — | — | — |
| exact | 0.7802 | 0.7379 | 0.8192 | — | — | — |
| Category contact | 0.6667 | 0.4443 | 0.9093 | — | — | — |
| partial | 0.5625 | 0.3157 | 0.8000 | — | — | — |

### 4.5 Comparison with development

Equal-date means below avoid allowing larger waves to dominate. Recovery compares four development block means with one final episode cohort. Policy rates use pooled household dates. For example, RFM recall averages 35/80 and 39/84 here, whereas the paired comparison pools 74/164 (45.12%).

| Measure | Development | Final |
| --- | ---: | ---: |
| Forest AP | 0.2146 | 0.2504 |
| Forest ROC area | 0.8641 | 0.8561 |
| Forest Brier | 0.0342 | 0.0356 |
| Forest recall at 10% | 0.4904 | 0.5000 |
| RFM recall at 10% | 0.4594 | 0.4509 |
| Conditional category AP | 0.3225 | 0.3884 |
| Conditional category Brier | 0.1332 | 0.1426 |
| Product top-one precision at 14 days | 0.4170 | 0.4173 |
| Category top-one precision at 14 days | 0.5814 | 0.5858 |
| Recovery AP | 0.7113 | 0.6995 |
| Recovery Brier | 0.2251 | 0.2229 |
| Proposed contact share | 0.2099 | 0.1626 |
| Explicit abstention share | 0.1775 | 0.2361 |

The higher category AP coincides with a higher conditional event rate than the development pooled rate of 17.96%. Probability error worsened despite stronger ranking. Category repeat probabilities also exceeded the observed rates in both waves. A stable household recall alone would conceal these changes.

## 5 · Personalised action and uncertainty

**D · Evidence-aware decisions.** The policy keeps the four clocks separate. It first monitors recent returns. A return in the last 28 days can carry its original forecast only if available. All 256 recent episodes at day 560 preceded the final recovery model's coverage. All 217 at day 616 had dated predictions. No artificial day-560 score was assigned.

Fewer than five household visits usually leads to abstention after recovery checks. A supported repeat forecast requires five gaps, coefficient of variation at most one, probability at least 0.50 and expected timing within 14 days or overdue. Conflicting repeat and risk signals prompt monitoring. Current momentum can suppress contact. High risk with at least 60% adjusted lines prompts monitoring before considering a subsidy. An offer review additionally requires declining activity, at least 100 recorded sales units and 28 days of silence. The remaining branches distinguish a general reminder, category warning, overdue repeat or upcoming item. The rules were frozen as assumptions. No joint probability is constructed.

| cut | Abstain | Category | Monitor | No action | Percentage | Product | Recovery monitoring | Reengage | Reminder |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 560 | 463 | 2 | 211 | 720 | 29 | 188 | 256 | 8 | 86 |
| 616 | 462 | 4 | 177 | 775 | 16 | 158 | 217 | 8 | 138 |

| policy | cut | n | contacts | coverage | abstain | offers | quick | products | exact14 | categories | cat14 | partial56 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Integrated | 560 | 1963 | 313 | 0.1594 | 0.2359 | 29 | 0.8859 | 224 | 0.7946 | 3 | 0.6667 | 0.5000 |
| Integrated | 616 | 1955 | 324 | 0.1657 | 0.2363 | 16 | 0.8613 | 240 | 0.7667 | 9 | 0.6667 | 0.6250 |
| None | 560 | 1963 | 0 | 0 | 0 | 0 | — | 0 | — | 0 | — | — |
| None | 616 | 1955 | 0 | 0 | 0 | 0 | — | 0 | — | 0 | — | — |
| Reminders | 560 | 1963 | 494 | 0.2517 | 0.4478 | 0 | 0.9467 | 440 | 0.7636 | 15 | 0.6000 | — |
| Reminders | 616 | 1955 | 469 | 0.2399 | 0.4777 | 0 | 0.9292 | 435 | 0.7425 | 15 | 0.7333 | — |
| Risk | 560 | 1963 | 196 | 0.0998 | 0 | 0 | 0.5641 | 0 | — | 0 | — | — |
| Risk | 616 | 1955 | 195 | 0.0997 | 0 | 0 | 0.4771 | 0 | — | 0 | — | — |

The integrated policy proposed 637 contacts including 45 offers. Contact rates were 15.94% and 16.57%. Explicit abstention was approximately 23.6% in both waves. Offer volume fell from 29 to 16 while reminders rose from 86 to 138. Stable coverage can conceal a changing mix.

**Denominator correction against the registered plan.** In the policy tables, the frozen audit compares nullable waiting times with 14 days. Missing waits remain missing and drop out of means and counts. Consequently these measures describe timing conditional on observing the relevant event within 56 days. This affects all contact policies. The separate top-one tests in §4.2 use every selected slot.

* For integrated contacts, `quick` is 264/298 and 267/310, or **531/608 (87.34%)** pooled. The published interval applies only to that conditional rate. The fractions are uniquely determined by the full-precision wave rates and feasible denominators (313 minus at most 80 lapses, and 324 minus at most 84). Including the 29 contacts without a recorded return gives **531/637 (83.36%)** for the planned all-contact denominator, derived from published aggregates only. Historical exposure cannot establish untreated return or contact effects.
* `products` and `categories` count targets with observed repeats, including qualifying reminders. Of these, 362/464 exact repeats (`exact14`) and 8/12 category repeats (`cat14`) occurred within 14 days. The export lacks total target counts for unconditional relevance. Neither conditional estimate measures success across all targets.
* Nine of 16 reengagement candidates subsequently exhibited partial absence (`partial56`, lower-case `partial` in the interval table). Upper-case `Partial` measures category review recall across 12,179 conditional absences. The small fallback and reengagement samples leave substantial uncertainty.
* The first registered example had 15 prior visit dates and last shopped five days ago. The model gave bread item 856942 a 73.66% repeat probability. It suggested an upcoming product with monitoring as the alternative. A 0.28% overall lapse estimate supplies little reason for an incentive. The notebook reproduces the decision from the stored input fields.

## 6 · Economic feasibility under hypothetical effects

For household i, V is half its prior 112-day recorded sales times a scenario margin and a lifetime multiplier. Expected contribution is the assumed incremental probability times V, less expected retailer cost. Baseline purchases cancel. Contact and overhead cost 0.20 currency units per booked slot. The reference scenario assumes 25% redemption, no external funding, and incremental probabilities of 0.004 for reminders, 0.006 for suggestions, 0.010 for category reengagement and 0.040 for offers. None of these assumptions comes from the holdout.

A binary programme selects at most one permitted pathway per household date, with passing always feasible. The maximum modelled full-redemption liability and slot limit apply separately in each wave. Guarded additionally caps expected spending at 7.50 CU per wave and ranks at quarter response. Actual losses can exceed that expected-spending ceiling.

| cut | scenario | budget | reserved | decisions | slots | offers | cost | retained | net |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 560 | Guarded | 30 | 5.2000 | 26 | 26 | 0 | 5.2000 | 0.1500 | 22.2783 |
| 560 | Growth | 100 | 99.0100 | 240 | 240 | 17 | 60.7379 | 1.9420 | 119.3750 |
| 560 | Mixed | 200 | 153.3400 | 313 | 313 | 29 | 85.2570 | 2.7240 | 269.8503 |
| 560 | Per thousand | 98.1500 | 96.9600 | 239 | 239 | 16 | 60.0755 | 1.9020 | 119.2976 |
| 560 | Retention | 100 | 99.8700 | 248 | 248 | 23 | 62.1436 | 2.2480 | 103.8151 |
| 616 | Guarded | 30 | 3.2000 | 16 | 16 | 0 | 3.2000 | 0.0940 | 15.0282 |
| 616 | Growth | 100 | 81.5500 | 240 | 240 | 12 | 56.3746 | 1.7240 | 101.4938 |
| 616 | Mixed | 200 | 109.4000 | 324 | 324 | 16 | 75.9337 | 2.2440 | 226.0046 |
| 616 | Per thousand | 97.7500 | 81.5500 | 240 | 240 | 12 | 56.3746 | 1.7240 | 101.4938 |
| 616 | Retention | 100 | 94.6000 | 250 | 250 | 16 | 61.1337 | 1.9480 | 85.0132 |

All ten portfolios met their limits. Retained denotes assumed incremental household periods. Repeated households can appear twice. Net and cost are modelled CU. Guarded used 30 CU and 100 slots per date with 18% margin. Mixed allowed 200 CU and 400 slots, a 30% margin, a 1.5 multiplier and equal objective weights. This comparison changes multiple assumptions. It cannot isolate budget alone. Per thousand scales 50 CU by the full eligible population per thousand households.

**Population-normalised scenario (Per thousand).** Across both waves, 479 decisions included 28 offers. The budget was 195.90 CU and reserved liability was 178.51 CU. **Expected spending was 116.45 CU** (`cost`) and **hypothetical net contribution was 220.79 CU** (`net`, already after expected spending). The scenario assumes 3.626 incremental retained household periods. Totals sum the unrounded wave values in FINAL_RESULTS.json before rounding currency to two decimals.

Growth and Retention both allow 100 CU and 250 slots per wave. Growth selected 480 household dates and reserved 180.56 of 200 CU. At the assumed response its net is +220.87 CU. Without any incremental effect, the same decisions would cost 117.11 CU at assumed redemption. Retention selects 498 dates and more offers. Its greater assumed retention comes with lower assumed contribution. These figures establish accounting feasibility only.

In the earlier equal-effect development comparison of 133 offer candidates, 10% required a 3.01-point incremental response to break even and 20% required 5.39 points. A 20% → 10% → 0% path required 7.21 points. A reminder-first path required 2.44 points under assumed stage reach. A future authorised pilot could review at 14 days, reduce after repeated visits, stop at expiry and monitor both subsequent blocks. Require verified termination before describing withdrawal and reassess renewed absence before further offers. The earlier numbers provide no evidence of an optimal schedule.

## 7 · Limitations and next study

Two adjacent origins give limited evidence about seasonality, retailer changes and portability. There is no independent retailer or unseen-customer test. Identifiers do not enter estimation but established households recur. Catalogue stability and availability of dated campaign records are assumptions. Changes in recording coverage, assortment, stockpiling or shopping elsewhere can resemble churn. The short panel prevents measuring lifetime value or permanent loss. Recorded sales and signed discounts cannot identify net margin or funding.

For a prospective test, randomise eligible households to usual activity, reminder and authorised offer paths. Log delivery, redemptions, contemporaneous promotions and contractual cost. Retain nonredeemers in assigned groups, predefine contact limits and report harms, margin displacement and sustained purchasing. Evaluate timing and eligibility separately from response. The current holdout is spent. Future changes require genuinely new observations.

## 8 · Reproduction and sources

The [README](README.md) gives the single-notebook entrypoint. [FINAL_CONFIG.json](FINAL_CONFIG.json) records the exact configuration and [FROZEN.sha256](FROZEN.sha256) records input and estimator fingerprints. [FINAL_RESULTS.json](FINAL_RESULTS.json) preserves the seven exact output tables and prediction digests. Development notebooks and the [research archive](DEVELOPMENT.md) retain the original comparisons. No estimation, threshold or policy code changed after registration. The only pre-registration integration correction aligned integer key types on a development-only rehearsal. No post-outcome corrective model analysis was needed.

### Verification record

* **Before evaluation.** Verified PR 10's merge, identical source tree and 84 passing tests. The supplied archive SHA-256 was `8def7216cb77b52fc0b013d4673cd1c890fc405594177bd833989d37f6dc0a86`. All entries in FROZEN.sha256 passed both before and after the registered run. The original trained bundle SHA-256 was `c478e03c400c9b80bf17568f831e579675665400ee797b28d6d87277e97f4d4b`.
* **After evaluation.** All 19 locked prediction and allocation artifacts matched their recorded hashes. All seven exported result tables matched the sealed reference exactly. In both waves, no future wait, hit or outcome fields appeared in the decision records. Recovery timestamps were bounded by the decision date. The seven new checks bring the complete passing suite to 91.
* **Independent reconstruction.** A separate workspace rebuilt the source ZIP into all 13 tables and regenerated development features and estimators. The manifest matched byte for byte. Five table files matched at byte level. All thirteen matched in row counts and order-independent sum and XOR of DuckDB row hashes. These diagnostics do not prove byte identity. The 11,357 × 57 matrix and 475-positive target vector agreed exactly by key.
* **Numerical variation.** The rebuilt estimator bundle had SHA-256 `07f492d9eb69687807d595c971fa1857459874a845b19cb2ea32936f89d08173`. Forest structure, thresholds and leaf values matched exactly, as did forest and RFM predictions on every development row. Replenishment and recovery bundles matched by joblib object hash. Conditional category logistic coefficients differed by at most 3.21 × 10⁻¹¹. The original frozen estimators remained authoritative. We did not evaluate substitute estimators on the holdout. Exact cross-runtime replication of tied queues or allocation choices cannot be guaranteed.
* **Notebook.** The single submission notebook ran in a fresh local Python 3.12 Jupyter kernel using the verified, completed evaluation. It replayed the day-560 candidate choices from as-of fields. All 12 notebook formats and stored execution outputs were checked. Notebooks 01–11 are supporting development records and were not re-executed during this phase. The browser could not load the hosted Google Colab service, so its installation, download and runtime paths remain unverified. A new runtime uses the pinned code, rebuilds from the original archive and compares its aggregates to the published values with explicit numerical tolerances.

### References

1. dunnhumby. [The Complete Journey, supplied Kaggle release](https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey). See [source audit](PHASE_1.md) and [data dictionary](DATA_DICTIONARY.md).
2. Breiman, L. (2001). [Random Forests](https://doi.org/10.1023/A:1010933404324). *Machine Learning*, 45, 5–32.
3. Saito, T. and Rehmsmeier, M. (2015). [The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets](https://doi.org/10.1371/journal.pone.0118432). *PLOS ONE*, 10, e0118432.
4. Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review*, 78, 1–3.
5. Efron, B. and Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
6. [Scikit-learn model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html) and [SciPy mixed-integer optimisation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html).
