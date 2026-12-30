# Phase 10 · Personalised retention recommendations

**Research question.** How often can an eligible household receive a specific, explainable candidate when different models describe different events? We compare six policies on the same 9,581 household dates. The integrated rules propose 2,011 contacts, including 133 hypothetical percentage offers. They also withhold contact on 1,079 recent returns. Frequent observed shopping after proposed contact makes unnecessary outreach a serious concern.

This is a development audit of decisions. No contact was delivered. The data provide no treatment response, untreated return probability, incremental retention or profit estimate. Days 561–711 remain locked.

## 1. Design and population

Start from merged Phase 9 at b8e7721. Run from the project root or notebooks directory after the preceding development notebooks. Keep the prepared tables and development scores local. The first run can replay Phase 8 to recover exact product identifiers. We retain one record at the close of each eligible date. At least four positive-unit grocery dates in the last 112 days and an initial visit by the start of that window establish eligibility. Repeated household dates are separate decisions. Simple proportions below weight decisions equally and provide no independent-household significance tests.

The catalogue separates observable reasons for considering contact from business instruments. Even for reminders the treatment effect is unknown. Costs are optional inputs. Missing values remain unknown. No action means there is no current trigger, monitoring means a signal warrants review and abstention means evidence is insufficient.

[Executed notebook](notebooks/10_Retention_Recommendation.ipynb) · [Implementation](retention_recommendation.py) · [Tests](test_retention_recommendation.py) · [Reproduction](README.md)

The catalogue includes no action, monitoring, abstention, recovery monitoring, reminders, product and category suggestions and category reengagement. Percentage and fixed-value discounts, free delivery, cashback, membership benefits and tapering are hypothetical. There is no evidence of delivery eligibility, subscription status or benefit economics.

## 2. Aligning evidence without blending probabilities

The episode day `t` remains visible even without a forecast. Only an available Phase 9 score has a `recovery_prediction_day` and `recovery_age_days` (cutoff minus prediction day, inclusive range 0–27). The 56-day outcome clock starts after that original prediction day. `recovery_applicable` signals a usable dated score. The companion `recovery_status` distinguishes applicable, no_recent_return, before_coverage and missing_prediction. Never carry a score forward from a different episode. The 201 before-coverage episodes occurred on days 253–279. They still qualify for monitoring.

* Phase 6 Forest measures absence of grocery visits for the next 56 days. The review band uses the top 10% within each date, following the earlier capacity benchmark.
* Phase 7 Logistic measures 56-day category absence conditional on continued grocery activity. Rank the original eligible category population before matching the selected department and commodity. A missing match conveys no category risk information. Other categories may also merit attention.
* Phase 8 selects the highest 14-day repeat probability within the first available tier. Preserve the five-gap minimum and 0.20 route floor. Exact products precede category fallback. Pooled broad evidence and abstentions cannot drive personalised item or category contact. The selected tier fixes the target grain. Weak regularity suppresses that route without searching for a more convenient target.
* Phase 9 History forecasts visits in both subsequent 28-day blocks from the actual return following 28 absent days. Recreate chronological scores with only labels mature before each validation block. Attach the latest such episode in the preceding 28 days including today. The score remains dated at return and its outcome window may be partly elapsed. A recent return before the first scoring block has no forecast. No recovery prediction is imputed.

The approved eligibility and scores are preserved. The decision engine sees historical visit dates, median cadence, sales, variety, adjustment evidence and ordered repeat preferences through the cutoff. Outcome windows start the next day. Replenishment timing and category risk can disagree even when both models are well specified.

The five origins run from day 280 through 504. Phase 8 selects 7,002 products, 1,877 categories, 600 broad forecasts and 102 abstentions. Among 1,079 recent returns, 878 have dated recovery scores and 201 lack one.

## 3. Ordered selection and uncertainty

First matching rule wins. All thresholds below are configurable assumptions or fixed research conventions. They are not fitted treatment thresholds.

1. Observe recent returns through recovery. A 0.50 recovery split changes the explanation only. It marks the midpoint for an uncertain event. The monitoring action is unchanged.
2. Require five household dates for active consideration, one above the eligibility minimum to test sensitivity to sparse history. Monitor any supported repeat that coincides with a high overall or conditional warning. A repeat is due when the expected median date is within 14 days or overdue, the coefficient of variation is at most one and the forecast is at least 0.50. These use the Phase 8 horizon, a dispersion guard and a simple majority threshold.
3. When the latest 56-day count holds or exceeds the preceding count and elapsed time is within typical cadence, suppress outreach absent a warning. This protects current momentum.
4. Under high overall risk, monitor when at least 60% of recent lines show adjustments. This Phase 9 sensitivity marker describes recorded purchases only. Otherwise require declining frequency, at least 100 sales units over 112 days and 28 days of silence for a hypothetical offer review. These round value and lapse markers carry forward earlier contrasts. Sales measure historical activity. A reminder takes priority over spending where these gates fail and momentum is weak. Strong momentum leads to monitoring.
5. For a supported conditional warning, suggest category reengagement. Otherwise remind on overdue repeats or suggest the upcoming product or category. With weak timing abstain from remaining targeted choices. Monitor residual declines and leave other households undisturbed.

Quality flags prioritise sparse history, conflict, then weak timing. They describe support rather than a calibrated confidence level. Separate fields retain missing evidence, conflicts and unknown treatment effects. A general reminder can still use household evidence alone.

| quality | n | conditional | recent | scored | contacts |
| --- | --- | --- | --- | --- | --- |
| Conflict | 26 | 26 | 3 | 3 | 0 |
| Sparse | 595 | 213 | 190 | 150 | 0 |
| Supported | 5810 | 5538 | 493 | 405 | 1832 |
| Timing weak | 3150 | 2521 | 393 | 320 | 179 |

There are 27 conflicting dates including one also classified sparse. None receives a contact. Of 956 high overall risk dates only 133 pass the hypothetical monetary gates.

## 4. Policy comparison and relevance

The no-contact policy is a reference. Recency triggers a general reminder after 28 days. Risk uses the overall review band. Uniform allocates a hypothetical offer to everyone. Reminders uses supported due repeats alone. Integrated applies the ordered safeguards. Contact volumes differ by design, so the comparison describes selection and cannot rank policy effectiveness.

Only after selection do we join actual visits in complete 56-day follow-up. Coverage means proposed contact fraction. Abstention is explicit. Quick measures a grocery return within 14 days among proposed contacts, a proxy for possibly redundant outreach in the historical environment. It can flag genuinely relevant reminders too. Product and category relevance measure the matching repeat within 14 days among each type of targeted repeat contact, including reminders. Partial56 counts continued grocery activity without the focal category among all reengagement candidates. Blank denominators are undefined.

| policy | n | contacts | coverage | abstain | offers | quick | products | exact14 | categories | cat14 | partial56 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Integrated | 9581 | 2011 | 0.210 | 0.178 | 133 | 0.880 | 1365 | 0.743 | 107 | 0.542 | 0.298 |
| None | 9581 | 0 | 0.000 | 0.000 | 0 | — | 0 | — | 0 | — | — |
| Recency | 9581 | 685 | 0.071 | 0.000 | 0 | 0.553 | 0 | — | 0 | — | — |
| Reminders | 9581 | 3023 | 0.316 | 0.368 | 0 | 0.931 | 2601 | 0.747 | 190 | 0.589 | — |
| Risk | 9581 | 956 | 0.100 | 0.000 | 0 | 0.556 | 0 | — | 0 | — | — |
| Uniform | 9581 | 9581 | 1.000 | 0.000 | 9581 | 0.817 | 0 | — | 0 | — | — |

| policy | Abstain | Category | Monitor | No action | Percentage | Product | Recovery monitoring | Reengage | Reminder |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Integrated | 1701 | 68 | 996 | 3794 | 133 | 994 | 1079 | 104 | 712 |
| None | 0 | 0 | 0 | 9581 | 0 | 0 | 0 | 0 | 0 |
| Recency | 0 | 0 | 0 | 8896 | 0 | 0 | 0 | 0 | 685 |
| Reminders | 3524 | 0 | 0 | 3034 | 0 | 0 | 0 | 0 | 3023 |
| Risk | 0 | 0 | 0 | 8625 | 0 | 0 | 0 | 0 | 956 |
| Uniform | 0 | 0 | 0 | 0 | 9581 | 0 | 0 | 0 | 0 |

![Decision mix and chronological contact coverage](phase10_distribution.png)

| group | None | Recency | Risk | Uniform | Reminders | Integrated |
| --- | --- | --- | --- | --- | --- | --- |
| None | 1.000 | 0.929 | 0.900 | 0.000 | 0.684 | 0.790 |
| Recency | 0.929 | 1.000 | 0.946 | 0.071 | 0.618 | 0.773 |
| Risk | 0.900 | 0.946 | 1.000 | 0.100 | 0.590 | 0.753 |
| Uniform | 0.000 | 0.071 | 0.100 | 1.000 | 0.316 | 0.210 |
| Reminders | 0.684 | 0.618 | 0.590 | 0.316 | 1.000 | 0.810 |
| Integrated | 0.790 | 0.773 | 0.753 | 0.210 | 0.810 | 1.000 |

## 5. Robustness and unsuccessful choices

**Offer allocation can move against outreach volume.** Raising the repeat floor from 0.35 to 0.50 to 0.65 reduces contacts from 2,466 to 2,011 to 1,495 while increasing hypothetical offers from 110 to 133 to 141. The 23 and then 8 extra offers previously triggered conflict monitoring. A higher threshold removes the due flag, allowing the existing high-risk and decline gates to apply. In this sweep the offer count rises monotonically with the floor. The counterintuitive result is that stricter repeat screening does not monotonically reduce every intervention type. Track both volumes separately.

Contact agreement includes joint silence. Integrated and risk-only disagree on 24.7% of dates. Integrated and reminders disagree on 19.0%. Reminder-only generates 3,023 contacts and 93.1% show quick returns. Integrated reduces volume while still flagging 88.0% quick returns. Its product relevance is 74.3% versus 54.2% for category fallback. Different selection and denominators prevent direct attribution to forecast grain. Only 31 of 104 reengagement targets subsequently show partial absence. These opportunities merit review before deployment.

Integrated contact coverage falls from 25.3% to 16.8%. Household frequency bands separate near-minimum histories, intermediate histories and roughly weekly or more active shoppers. Contacts concentrate in the last group, where quick returns reach 94.1%. Three exact targets in the lowest band provide very little evidence. Both population mix and forecast drift could contribute. Recheck coverage and calibration before changing thresholds.

Vary one assumption at a time. Repeat floors 0.35 and 0.65 bracket the majority threshold. Eight visits tests stronger support. Risk bands halve or double the benchmark. Shares use Phase 9 alternatives of 40% and 80%. Higher value doubles the gate. Regular only lowers the variation cap to 0.75. Changed counts compare action labels with default. A stricter timing gate can remove a conflict and expose an offer rule, so lower outreach need not reduce offer counts.

| cut | n | contacts | coverage | abstain | offers | quick | products | exact14 | categories | cat14 | partial56 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 280 | 1911 | 483 | 0.253 | 0.160 | 31 | 0.889 | 301 | 0.698 | 38 | 0.579 | 0.257 |
| 336 | 1887 | 420 | 0.223 | 0.154 | 27 | 0.881 | 296 | 0.760 | 24 | 0.792 | 0.190 |
| 392 | 1890 | 406 | 0.215 | 0.183 | 25 | 0.888 | 294 | 0.779 | 19 | 0.421 | 0.400 |
| 448 | 1924 | 372 | 0.193 | 0.187 | 21 | 0.882 | 254 | 0.720 | 13 | 0.462 | 0.333 |
| 504 | 1969 | 330 | 0.168 | 0.203 | 29 | 0.850 | 220 | 0.759 | 13 | 0.231 | 0.444 |

| support | n | contacts | coverage | abstain | offers | quick | products | exact14 | categories | cat14 | partial56 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4–5 | 1148 | 112 | 0.098 | 0.391 | 29 | 0.659 | 3 | 0.667 | 0 | — | 0.231 |
| 6–11 | 2765 | 389 | 0.141 | 0.131 | 72 | 0.675 | 114 | 0.675 | 33 | 0.545 | 0.292 |
| 12+ | 5668 | 1510 | 0.266 | 0.157 | 32 | 0.941 | 1248 | 0.749 | 74 | 0.541 | 0.346 |

| variant | contacts | offers | abstentions | changed |
| --- | --- | --- | --- | --- |
| Default | 2011 | 133 | 1701 | 0 |
| Lower repeat | 2466 | 110 | 1701 | 567 |
| Higher repeat | 1495 | 141 | 1701 | 540 |
| Strict support | 1752 | 61 | 2631 | 930 |
| Narrow risk | 1908 | 92 | 1823 | 222 |
| Wide risk | 2244 | 185 | 1502 | 536 |
| Lower share | 1783 | 24 | 1701 | 228 |
| Higher share | 2129 | 180 | 1701 | 118 |
| Higher value | 2011 | 62 | 1701 | 71 |
| Regular only | 1251 | 136 | 3043 | 1347 |

## 6. Real examples and failure modes

For each pattern select the middle row ordered by repeat score, date and anonymous key. Partial and repeat miss deliberately use observed follow-up to illustrate outcomes after selection. The cases omit household identifiers. Wait columns are days from decision to the first matched visit within 56 days. A blank wait means no matching visit. The category column is context even when no category is targeted.

| group | cut | Forest | Logistic | prob | recovery | freq | recency | share | value112 | action | alternative | wait | cat_wait | item_wait |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Overall | 448 | 0.429 | 0.274 | 0.337 | — | 12 | 77 | 0.500 | 162.310 | Percentage | Reminder | 10 | 10 | 10 |
| Partial | 280 | 0.090 | 0.395 | 0.293 | — | 7 | 17 | 0.710 | 109.590 | Reengage | Monitor | 4 | — | — |
| Repeat miss | 448 | 0.003 | 0.022 | 0.681 | — | 21 | 4 | 0.450 | 179.170 | Reminder | Monitor | 16 | 16 | 16 |
| Active | 504 | 0.000 | 0.030 | 0.596 | — | 14 | 1 | 0.562 | 446.600 | No action | Monitor | 5 | 26 | 26 |
| Adjustments | 280 | 0.168 | — | 0.325 | — | 7 | 37 | 0.684 | 46.100 | Monitor | No action | 5 | — | — |
| Recovery | 392 | 0.221 | — | 0.369 | 0.517 | 4 | 16 | 0.392 | 127.200 | Recovery monitoring | Monitor | 16 | 16 | — |
| Conflict | 392 | 0.188 | 0.242 | 0.613 | — | 7 | 37 | 0.455 | 22.900 | Monitor | No action | 29 | 29 | — |
| Sparse | 392 | 0.193 | 0.242 | 0.298 | — | 4 | 23 | 0.750 | 19.670 | Abstain | Monitor | 29 | 29 | 29 |

* Overall had 77 days of silence and declining activity with substantial recorded value. That passes the illustrative offer gate ahead of a reminder, yet the household shopped ten days later. This is a plausible unnecessary offer.
* Partial had a conditional warning for bread. Category review takes precedence over passive observation because the household remained relatively active. Groceries returned on day four and bread stayed absent.
* Repeat miss had a 0.681 exact repeat forecast for flavoured water. Overdue timing favoured a reminder over waiting. The item returned on day 16, outside the intended horizon.
* Active shopped yesterday with stable activity. A milk forecast alone does not outweigh the risk of redundant contact.
* Adjustments had 68.4% adjusted lines and an overall warning. Monitor the warning while withholding a discount whose necessity is unknown.
* Recovery had a dated 0.517 recovery forecast. Allow both halves to mature before considering renewed outreach despite overall risk.
* Conflict combines a 0.613 repeat forecast with an absence warning. Monitoring preserves both signals. A repeat reminder would have missed the 14-day window.
* Sparse has four visits. An overall warning alone cannot clear the evidence gate. Defer the reminder pending further history.

## 7. Adaptive lifecycle and downstream contract

Every candidate records `evidence_source` for historical observations and out-of-time forecasts. Visit counts and sales are observations. Forest, Logistic, prob and recovery are predictions. `action_status` separates hypothetical_contact from passive_proposal. Neither implies delivery. `hypothetical_benefit` flags the narrower financial subset. `observed_cost` stays null, with `cost_status` and `causal_effect_status` both unknown, including for passive choices. A cost supplied to the catalogue is an assumption in a separate field and cannot establish realised cost or effectiveness.

The cross-sectional candidate is a proposal. It grants no contact or payment authority. Keep an independent Stage per household for a future authorised episode. Monitoring can move to one reminder after disengagement. An initial incentive additionally requires continued disengagement, zero visits since review and explicit authorisation. Permit one continuation for persistent disengagement. Two visit dates at review can trigger reduction, reflecting repeated purchasing evidence. This short operational check is weaker than the full Phase 9 endpoint. Withdraw on the next reduced review, a duration cap, verified expiry or loss of authorisation. Do not increase a reduced rate.

Require verified termination before post-withdrawal monitoring. A completed campaign cannot supply that evidence. After cooldown, renewed disengagement leads to reassessment. A spent episode cannot restart automatically. The caller must review at scheduled dates, enforce expiry independently and record consent, prior contacts, authorisations and benefit status. The illustrative fortnight review follows repeat timing, three intervals bound the offer and 56 days allow recovery observation. The 20% → 10% → 0% sequence is hypothetical. No logged treatment trajectory can validate these assumptions.

Use intelligence() once per development replay and decide(x, policy, cfg) for candidate records. The local data/phase10/decisions.csv contains integrated recommendations only. Join catalogue(costs) by action with a many-to-one check. Retain Config and Schedule with any downstream run. Monetary units, eligibility, cost basis, response assumptions and funding remain external. No budget allocation or response modelling is performed.

| Fields | Interpretation |
| --- | --- |
| h, cut, policy | Household, close of study day and rule set |
| Forest, Logistic, level, prob, t, recovery | Distinct overall, matched category, routed repeat and dated recovery evidence |
| freq, recent, prior, typical, recency, value112, share | Visit counts, median gap, days since visit, recorded sales and adjusted line fraction |
| dept, cat, item, repeat_gaps, cv, elapsed, median_gap | Historical forecast context |
| action, target_dept, target_cat, target_item | Selected proposal and applicable target only |
| reason, quality, missing, alternative, assumption | Explanation and uncertainty |
| contact, hypothetical_benefit, review_day, review_if | Proposed outreach, benefit flag and next check |

Keep wait columns and retrospective examples separate from decision data. The engine cannot assess contact fatigue from historical assignment alone. No observed pattern identifies the best treatment, schedule or spending level.

## Conclusion

Retain the integrated rules as an auditable research baseline. Review sparse and conflicting evidence, high quick-return rates, category misses and changes across dates before operational use. No Phase 11 optimisation or treatment-response simulation has been undertaken.
