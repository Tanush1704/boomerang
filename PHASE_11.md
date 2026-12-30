# Phase 11 · Business and budget optimisation

**Research question.** With the same eligible households, how do costs, response assumptions, competing objectives and scarce contacts change the proposed allocation?

The 100 CU reference budget per wave selects 1,237 household decisions across five waves. Under the illustrative response model their net contribution is +652.13 CU. Keeping that selection and setting the effect to zero changes the result to −296.21 CU. This reversal is the central limitation of economic ranking with observational data. All economic outputs are scenarios. No offers, payments or contacts occurred.

**Scope.** Start from the corrected Phase 10 export at 3bffe48. Use development history through day 560 only. Days 561–711 remain locked. Each wave is a separate decision exercise. Earlier predictions describe different events and never supply causal effects.

[Executed analysis](notebooks/11_Business_Optimisation.ipynb) · [Allocation code](business_optimisation.py) · [Tests](test_business_optimisation.py) · [Reproduction](README.md)

## 1. Economic evidence and population

Run from the repository root or notebooks directory with the pinned stack, prepared tables and corrected decisions.csv. The audit uses positive-unit grocery lines, including zero-sales transactions. Sum signed financial fields separately. Aggregate baskets before taking their median. Count household visit dates across baskets. Count completed assignments independently of sales. Redemptions cover development events, potentially multiple per assignment or outside the completed set.

Gross list sales would require valid undiscounted prices. The recorded sales field is our purchasing proxy. It cannot establish either verified net cash receipts or a gross-to-net bridge. Adding back all three adjustment fields risks overlapping discounts and unknown funding. No reliable cost of goods, retailer reimbursement, delivery expense, customer margin or incremental profit is identified. Manufacturer identity and coupon matching do not establish who paid. Assignment and redemption do not prove exposure or incremental purchasing.

The allocation unit is an eligible household at close of day 280, 336, 392, 448 or 504. Each 56-day window is complete. Only 2,011 of 9,581 decisions propose contact. Preserve the 133 offer candidates and all 1,079 recovery monitoring decisions. Recovery dates remain episode-specific. There are 878 dated scores, 201 returns before prediction coverage and 8,502 dates without a recent return. Passive decisions cannot be upgraded by extra money.

| case | lines | recorded | retail | coupon | matched | baskets | median_basket | visit_days | homes | assignments | redeemed_assignments | redemption_events |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1695048 | 4630104.8000 | -966214.6100 | -18681.7100 | -5053.9200 | 177453 | 13.8000 | 154339 | 2497 | 4259 | 508 | 1313 |

## 2. Accounting before allocation

Use currency units (CU) on the numeric scale of the sales field, with 100 cents per unit. There is no exchange-rate assumption. The following round numbers are stress-test inputs without empirical treatment calibration.

* For prior 112-day recorded sales S and visit days F use a hard eligible spend limit B = min(80, S/F). Restrict each window to one use against that capped amount. The average visit is a proxy, distinct from the observed median basket. Assume full eligible spend on redemption. A 10% voucher therefore reimburses at most 0.10 B. A capped 20% voucher additionally limits reimbursement to 4 CU.
* Let V = max(S,0) × 56/112 × margin × lifetime multiplier. A 25% margin and multiplier one value a single incremental 56-day purchasing period. Half and double multipliers test weaker and stronger continued purchasing. These are value sensitivities. No survival curve or observed CLV is available. Summing multi-period proxies across repeated dates can overlap and cannot represent a realised lifetime portfolio.
* Assume a common 0.80 baseline probability of shopping solely to check scenario feasibility and illustrate natural-purchaser exposure. A contact changes that probability by an assumed absolute delta. Net = delta × V − C. Baseline purchases cancel. The reference deltas are 0.004 for reminders, 0.006 for product or category suggestions, 0.010 for category reengagement and 0.040 for each offer path. The ladder tests progressively stronger assumed contact effects. Equal offer effects isolate cost differences. The uniform baseline is deliberately independent of predictive risk. Neither it nor the ladder estimates real responses.
* Each booked slot costs 0.15 for contact and 0.05 for allocated operating overhead. Both remain committed if later contact is cancelled. Expected cost C adds the retailer share of face amounts times stage reach times redemption (25%). Supplier funding is zero unless specified. No incremental fixed platform fee or sunk monitoring expense is charged. Pass, monitoring and verified withdrawal have zero new spend and zero incremental benefit by convention.
* Reserve full retailer liability for every possible stage plus booked operations, rounded up per candidate to cents. Floor budget to cents. Keep expected cost unrounded for objective accounting. Reserve compliance assumes hard caps, enforced expiry, one use per window, committed funding and no unmodelled fees. Break-even delta is C/V when V is positive. At zero value a positive cost cannot break even. For a common effect the group threshold is sum(C)/sum(V).

## 3. Feasible choices and solution method

Offer only the approved Phase 10 candidate plus an optional lower-commitment reminder for contactable households. Generic reminders for reengagement or monetary cases do not inherit an exact product claim. Recommendations retain their original targets. For percentage candidates allow 10% and 20% by default. Alternatives require explicit menus. Sparse and conflicting evidence blocks contact. Supported-only removes weak timing too. Consent, channel access and real contact history are unavailable. These are offline proposals with assumed permission for comparison, never an execution list.

For each date independently solve a binary multiple-choice knapsack. Each household can select at most one pathway, including the implicit all-zero pass. Sum of reserved cents cannot exceed the date budget. Total booked slots cannot exceed capacity. A pathway may include two or more staged reviews. No budget carries forward. The next decision is 56 days later. No model feedback, fatigue or cross-wave treatment history is simulated.

Maximise the sum of (1−w) × net + w × 50 × delta. The 50 CU preference scale equals the reference reminder cost per assumed incremental period. It is adjustable. At w=0 maximise contribution, at w=1 maximise assumed retention. Intermediate weights trade the two. The conservative variant maximises net at one quarter of the assumed response. Two constraints apply independently in each wave.

* **Expected spending** includes committed operations and probability-weighted redemptions. The conservative policy caps this amount at 25% of the wave budget by default. The parameter `loss_fraction` controls this share. Actual spending may exceed this expected amount. Real-world losses can exceed this limit.
* **Maximum reserved liability** assumes all possible stages redeem in full under the stated contractual caps. Every policy must reserve this amount within 100% of the wave budget. With a 100 CU budget, an expected cost of 20 CU and a reserve of 80 CU meet both constraints, even though the reserve exceeds 25 CU.

SciPy MILP calls HiGHS with binary bounds and zero relative gap. Drop nonpositive scores since passing is feasible. Stable household and instrument ordering and a tiny reserve penalty (at most 1e−9 across a feasible portfolio) favour lower exposure within numerical tolerance. Residual ties use the pinned solver's choice. Equivalent portfolios can differ across solver versions. Reject unsuccessful solves, duplicate awards and overspending. A regression test compares the solver with enumeration on a small real subset.

| cut | eligible | decisions | homes | offers | reserved | cost | retained | net |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 280 | 1911 | 250 | 250 | 14 | 98.8900 | 62.2072 | 1.8700 | 136.5946 |
| 336 | 1887 | 250 | 250 | 10 | 83.8100 | 58.4404 | 1.7380 | 128.5877 |
| 392 | 1890 | 250 | 250 | 9 | 83.8100 | 58.4411 | 1.7420 | 138.9216 |
| 448 | 1924 | 250 | 250 | 10 | 76.5200 | 56.6124 | 1.7680 | 122.3698 |
| 504 | 1969 | 237 | 237 | 15 | 99.8900 | 60.5046 | 1.8320 | 125.6571 |

## 4. Operating settings and scale

Guarded uses 30 CU and 100 slots per wave, an 18% margin, unit lifetime and a 7.50 CU expected-spending ceiling alongside the 30 CU full-liability ceiling. Growth uses 100 CU, 250 slots, 25% margin and contribution ranking. Mixed uses 200 CU, 400 slots, 30% margin, lifetime 1.5 and equal objective weights. The latter two permit the entire reserve to be exposed. These are joint changes in operating assumptions. Separate one-factor experiments isolate drivers.

The normalised alternative uses 50 CU per thousand Phase 6 eligible decision records at each date, close to 100 CU for two thousand households. It provides 479.05 CU across dates versus 500 CU fixed. The denominator includes passive decisions so changes in the candidate policy do not automatically increase resources.

Tables sum across waves. Decisions count selected household periods, homes count distinct selected households, offers count monetary paths, use is reserved divided by available budget. Cost is expected scenario spending. Retained sums incremental probability differences in household periods. It can be fractional or negative. Cost per incremental period is undefined for nonpositive denominators.

| scenario | budget | reserved | use | decisions | homes | slots | offers | cost | retained | net | per_retained | frequent | high_value | share_top |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Guarded | 150 | 32.6000 | 0.2173 | 163 | 97 | 163 | 0 | 32.6000 | 0.9600 | 142.7639 | 33.9583 | 0.9877 | 1 | 0.2086 |
| Growth | 500 | 442.9200 | 0.8858 | 1237 | 713 | 1237 | 58 | 296.2057 | 8.9500 | 652.1308 | 33.0956 | 0.9167 | 0.8731 | 0.0651 |
| Mixed | 1000 | 786.7000 | 0.7867 | 1902 | 1093 | 1902 | 133 | 481.8058 | 15.1320 | 1527.3082 | 31.8402 | 0.7771 | 0.6046 | 0.0453 |
| Per thousand | 479.0500 | 436.5300 | 0.9112 | 1240 | 713 | 1240 | 57 | 295.0596 | 8.9260 | 651.9567 | 33.0562 | 0.9177 | 0.8718 | 0.0654 |

## 5. Baselines under common ceilings

The first three ceilings are 25, 100 and 200 CU per date with 250 slots. A separate saturation experiment uses 300 CU and 500 slots so all 2,011 contact candidates can receive equal reminders. Compare methods within each setting. The highest-budget experiment doubles contact capacity from 250 to 500 slots per wave. Its difference from the preceding setting cannot be attributed to budget alone. The chart pairs per-wave limits with net totals across five waves.

* Equal gives each eligible date an identical reminder. When resources bind, ration by a seeded permutation (110) per wave.
* Risk and Value prioritise descending Forest and recorded sales respectively. Use the primary suggestion and the first allowed offer size. Neither ordering assumes those quantities are response probabilities.
* Cheap ranks all alternatives by expected cost, then reserve, household and primary preference.
* Integrated preserves the Phase 10 primary proposal, using an illustrative queue of offer, reengagement, reminder, product, then category and descending overall risk within each. This priority is an additional scheduling convention.
* Greedy queues skip unaffordable rows, use household order to settle remaining ties and can spend on negative-net contacts. Optimised may substitute a reminder or pass. This comparison includes those action differences as well as ranking.

At 25 CU, risk ranking gives slightly negative aggregate net while historical value comes close to the model objective. At 100 CU the 23.45 CU difference between value ranking and optimisation depends entirely on assumed economics. Doubling that ceiling adds less than one CU to optimised net with capacity unchanged. These are within-model comparisons.

| scenario | reserved | decisions | offers | cost | retained | net | frequent |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 25 Equal | 125 | 625 | 0 | 125 | 2.5000 | 102.8277 | 0.7456 |
| 25 Risk | 124.5100 | 94 | 38 | 45.1778 | 1.7440 | -0.8593 | 0.1596 |
| 25 Value | 125 | 625 | 0 | 125 | 3.4060 | 467.8967 | 0.9808 |
| 25 Cheap | 125 | 625 | 0 | 125 | 3.3980 | 167.4166 | 0.7680 |
| 25 Integrated | 124.5400 | 54 | 42 | 39.1758 | 1.8000 | 12.4406 | 0.2963 |
| 25 Optimised | 125 | 625 | 0 | 125 | 3.5820 | 477.7814 | 0.9728 |
| 100 Equal | 250 | 1250 | 0 | 250 | 5.0000 | 201.1482 | 0.7504 |
| 100 Risk | 499.5500 | 529 | 130 | 204.0729 | 7.3180 | 57.2178 | 0.3251 |
| 100 Value | 356.3100 | 1250 | 22 | 276.5519 | 7.4920 | 628.6852 | 0.9288 |
| 100 Cheap | 250 | 1250 | 0 | 250 | 6.7520 | 336.6465 | 0.7600 |
| 100 Integrated | 499.5500 | 500 | 132 | 199.7203 | 7.2520 | 57.9188 | 0.3680 |
| 100 Optimised | 442.9200 | 1237 | 58 | 296.2057 | 8.9500 | 652.1308 | 0.9167 |
| 200 Equal | 250 | 1250 | 0 | 250 | 5.0000 | 201.1482 | 0.7504 |
| 200 Risk | 656.3000 | 1250 | 133 | 351.4058 | 11.4000 | 275.0218 | 0.6024 |
| 200 Value | 361.4600 | 1250 | 23 | 277.8379 | 7.5260 | 628.4977 | 0.9280 |
| 200 Cheap | 250 | 1250 | 0 | 250 | 6.7520 | 336.6465 | 0.7600 |
| 200 Integrated | 656.3000 | 1250 | 133 | 351.4058 | 11.0380 | 252.1758 | 0.6208 |
| 200 Optimised | 459.7700 | 1250 | 65 | 302.3566 | 9.2620 | 652.7179 | 0.9112 |
| 300 Equal | 402.2000 | 2011 | 0 | 402.2000 | 8.0440 | 316.6846 | 0.7509 |
| 300 Risk | 808.5000 | 2011 | 133 | 503.6058 | 15.5800 | 620.7102 | 0.7509 |
| 300 Value | 808.5000 | 2011 | 133 | 503.6058 | 15.5800 | 620.7102 | 0.7509 |
| 300 Cheap | 402.2000 | 2011 | 0 | 402.2000 | 10.7920 | 569.0287 | 0.7509 |
| 300 Integrated | 808.5000 | 2011 | 133 | 503.6058 | 15.5800 | 620.7102 | 0.7509 |
| 300 Optimised | 547.3800 | 1518 | 78 | 364.4437 | 11.1900 | 670.0766 | 0.8775 |

## 6. Contribution versus retention

At 100 CU and 250 slots, moving from financial to retention priority raises assumed incremental household periods from 8.950 to 11.296 while reducing net from 652.13 to 506.65 CU. The intermediate solutions illustrate attainable trade-offs. They do not enumerate every efficient integer solution. Guard accepts lower values of both reference objectives to restrict expected spending under the assumed redemption rates. Its metrics below use the same reference response as the others.

Frequent means 12 or more visits in 112 days, following Phase 10. High value marks 500 recorded sales units, a round concentration diagnostic. Both are fractions of selected decisions. Share top is the ten highest-cost households' share of expected spending across all dates. The reference allocation favours frequent shoppers, including people who may already be likely to buy. This concentration follows mechanically from the value proxy and constant action effects. Review equity and relevance before testing.

| scenario | budget | reserved | use | decisions | homes | slots | offers | cost | retained | net | per_retained | frequent | high_value | share_top |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 500 | 442.9200 | 0.8858 | 1237 | 713 | 1237 | 58 | 296.2057 | 8.9500 | 652.1308 | 33.0956 | 0.9167 | 0.8731 | 0.0651 |
| 0.25 | 500 | 498.6800 | 0.9974 | 1250 | 751 | 1250 | 92 | 312.0517 | 10.3080 | 644.4104 | 30.2728 | 0.8856 | 0.8360 | 0.0572 |
| 0.5 | 500 | 497.5800 | 0.9952 | 1249 | 778 | 1249 | 101 | 311.6115 | 10.8660 | 626.0578 | 28.6777 | 0.8559 | 0.7958 | 0.0478 |
| 0.75 | 500 | 497.5100 | 0.9950 | 1250 | 811 | 1250 | 102 | 311.7422 | 11.1420 | 603.0396 | 27.9790 | 0.8360 | 0.7272 | 0.0491 |
| 1 | 500 | 492.8300 | 0.9857 | 1250 | 856 | 1250 | 102 | 310.5712 | 11.2960 | 506.6512 | 27.4939 | 0.7984 | 0.6104 | 0.0422 |
| Guard | 500 | 69.7800 | 0.1396 | 344 | 212 | 344 | 1 | 69.0439 | 2.0360 | 343.9303 | 33.9116 | 0.9884 | 0.9971 | 0.1072 |

| objective | Category | Product | Reengage | Reminder | Ten |
| --- | --- | --- | --- | --- | --- |
| 0 | 22 | 836 | 33 | 288 | 58 |
| 0.25 | 23 | 834 | 47 | 254 | 92 |
| 0.5 | 23 | 833 | 87 | 205 | 101 |
| 0.75 | 31 | 892 | 104 | 121 | 102 |
| 1 | 60 | 940 | 104 | 44 | 102 |
| Guard | 0 | 303 | 3 | 37 | 1 |

## 7. Discount amount, duration and funding

Price every strategy separately on the same 133 approved percentage candidates, without rationing. These totals describe full-cohort exposure and may exceed an operating budget. Positive counts strictly positive model net. Primary fixed offers last one 14-day window. Review at each expiry. Repeated fixed offers use two or four windows with reach 1, 0.5, 0.25, 0.125. Delta applies once per pathway. Repetition by itself earns no additional retention credit.

For tapering, book a 20% window then a possible 10% window, then zero. Review activity at day 14. Consider reduction only with renewed purchasing evidence such as two visit dates and continuing authorisation. Otherwise stop this short path and reassess. Reminder-first books a reminder and allows a 10% offer only after persistent disengagement with no intervening visit and explicit approval. Assume half reach stage two in either illustration. The reviewed Phase 10 state machine remains unchanged. These are stylised cost paths, with no historical transitions inferred. Verify expiry before post-withdrawal monitoring. Repeated subsidy could displace ordinary purchases or encourage waiting. Neither mechanism is identified.

The optional fixed voucher covers min(5,B), free delivery costs 6, cashback is 5% of B and membership costs 8 per redeemed window. They appear only in an explicit equal-response illustration. The scenario engine excludes these instruments when their response is unspecified. Their apparent ranking follows assumed rates and ignores unavailable channel and contract eligibility.

Across all candidates the required gains for 10% and 20% are 3.01 and 5.39 percentage points. At the assumed four points, doubling reimbursement reverses the aggregate sign. The capped 20% case requires 3.53 points. Taper requires 7.21 points. The cheaper reminder-first result depends on preserving the same four-point pathway response despite fewer offers.

For a separate natural-purchaser sensitivity assume no induced losses, redemption requires a purchase and each redemption uses the full capped face F. At most delta of the population can be newly induced purchasers. Expected reimbursement on otherwise purchasing customers therefore lies between F × max(0,r−delta) and F × min(r,baseline), summed over decisions at redemption probability r. This is a hypothetical decomposition of included costs. Do not subtract it again.

| instrument | n | slots | reserve | cost | benefits | required | delta | net | positive |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Monitor | 133 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Reminder | 133 | 1 | 26.6000 | 26.6000 | 0 | 0.0063 | 0.0040 | -9.5903 | 22 |
| Ten | 133 | 1 | 432.9000 | 128.0058 | 101.4058 | 0.0301 | 0.0400 | 42.0912 | 78 |
| Twenty | 133 | 1 | 838.4600 | 229.4115 | 202.8115 | 0.0539 | 0.0400 | -59.3146 | 29 |
| Capped | 133 | 1 | 520.8700 | 150.1150 | 123.5150 | 0.0353 | 0.0400 | 19.9819 | 56 |
| Taper | 133 | 2 | 1270.7100 | 306.7144 | 253.5144 | 0.0721 | 0.0400 | -136.6174 | 11 |
| Reminder first | 133 | 2 | 459.5000 | 103.9029 | 50.7029 | 0.0244 | 0.0400 | 66.1941 | 108 |
| Fixed value | 133 | 1 | 691.6000 | 192.8500 | 166.2500 | 0.0454 | 0.0400 | -22.7530 | 42 |
| Free delivery | 133 | 1 | 824.6000 | 226.1000 | 199.5000 | 0.0532 | 0.0400 | -56.0030 | 31 |
| Cashback | 133 | 1 | 230.0800 | 77.3029 | 50.7029 | 0.0182 | 0.0400 | 92.7941 | 133 |
| Membership | 133 | 1 | 1090.6000 | 292.6000 | 266 | 0.0688 | 0.0400 | -122.5031 | 20 |
| Withdrawal | 133 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

| offer | lower | upper |
| --- | --- | --- |
| Ten | 85.1808 | 101.4058 |
| Twenty | 170.3617 | 202.8115 |
| Capped | 103.7526 | 123.5150 |

## 8. Sensitivity and downside

Hold the reference selection fixed and multiply all deltas by −0.5, 0, 0.25, 1 and 2. These give adverse, null, low, moderate and high response at unchanged redemption. The adapted column reoptimises as though the corresponding assumptions were known. This is an information benchmark. At low response the frozen selection loses 59.12 CU. Passing wins at null and adverse response. The frozen break-even multiplier is approximately 0.312. No data establish probabilities or correlations over these scenarios, so the grid avoids false precision from a fitted-looking Monte Carlo distribution.

One-factor variants hold other reference settings fixed. New choices count selected household-date-instrument triples absent from the reference. A smaller portfolio can have zero additions. Higher redemption raises costs across all recipients and reduces offers from 76 at 5% to 16 at 60%. Longer exposure reduces selected offers to 21 and then 8. External half funding increases them to 117. A hypothetical extra four points for 20% makes that option competitive. Missing response for unsupported benefits reproduces the no-offer menu. Zero margin is a stress test, distinct from an unknown margin, which requires a declared scenario.

The Phase 10 repeat floor is replayed on the original historical inputs. Moving from 0.35 to 0.65 raises eligible offers from 110 to 141 as fewer conflicts suppress them. The allocator selects 49 and 73 respectively, while total allocation falls. A tighter threshold can shift spending toward incentives.

| multiplier | frozen_net | frozen_retained | adapted_net | adapted_decisions |
| --- | --- | --- | --- | --- |
| -0.5000 | -770.3740 | -4.4750 | 0 | 0 |
| 0 | -296.2057 | 0 | 0 | 0 |
| 0.2500 | -59.1216 | 2.2375 | 34.1996 | 344 |
| 1 | 652.1308 | 8.9500 | 652.1308 | 1237 |
| 2 | 1600.4673 | 17.9000 | 1611.5345 | 1250 |

| scenario | reserved | decisions | offers | cost | retained | net | new_choices |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Reference | 442.9200 | 1237 | 58 | 296.2057 | 8.9500 | 652.1308 | 0 |
| Margin 10% | 176.8700 | 762 | 9 | 158.5040 | 4.6440 | 119.8962 | 0 |
| Margin 40% | 496.2600 | 1250 | 75 | 311.4738 | 9.6000 | 1226.8152 | 31 |
| Redeem 5% | 499.5500 | 1227 | 76 | 258.0889 | 9.5100 | 700.1965 | 18 |
| Redeem 60% | 283.5700 | 1241 | 16 | 269.3609 | 7.4980 | 616.4993 | 46 |
| Half value | 250.4900 | 970 | 20 | 208.0963 | 6.1680 | 195.2791 | 0 |
| Double value | 499.5300 | 1250 | 75 | 312.2909 | 9.6000 | 1611.5345 | 31 |
| Contact 0.45 | 494.9300 | 747 | 39 | 403.8080 | 5.5960 | 324.9948 | 0 |
| Two windows | 385.6300 | 1228 | 21 | 275.2465 | 7.6120 | 623.7818 | 28 |
| Four windows | 341.8900 | 1226 | 8 | 260.7619 | 7.1520 | 612.8197 | 39 |
| Half funding | 434.9700 | 1250 | 117 | 296.0971 | 11.0440 | 689.2247 | 59 |
| Capacity 100 | 236.9700 | 500 | 35 | 134.2038 | 4.0840 | 449.1537 | 0 |
| Capacity 450 | 487.2400 | 1482 | 60 | 344.0346 | 10.3640 | 667.3409 | 249 |
| Supported only | 360.3600 | 1242 | 33 | 276.3502 | 8.1160 | 629.6094 | 41 |
| Taper only | 322.2900 | 1236 | 9 | 264.2601 | 7.2380 | 613.1898 | 57 |
| No offers | 247.6000 | 1238 | 0 | 247.6000 | 6.9260 | 609.7664 | 59 |
| Missing response | 247.6000 | 1238 | 0 | 247.6000 | 6.9260 | 609.7664 | 59 |
| 20 gains 4pp | 498.1000 | 1228 | 48 | 308.6606 | 10.3500 | 695.9057 | 54 |
| No margin | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Floor 0.35 | 404.7500 | 1250 | 49 | 288.6205 | 8.6880 | 667.1482 | 130 |
| Floor 0.65 | 462.9000 | 1120 | 73 | 283.6332 | 8.8780 | 585.6939 | 163 |

![Objective trade-offs, downside, break-even and matched ceilings](phase11_business.png)

## 9. Anonymised allocation examples

Select the middle historical sales observation within each named pattern. These examples deliberately illustrate contrasts. Prob is a selected Phase 8 repeat forecast. Forest is Phase 6 overall risk. Neither enters the incremental benefit formula. Choice is the reference portfolio, tight is 25 CU, bonus adds four points to the 20% assumption, retention uses w=1. Ten, Twenty and Taper are reference net CU on eligible offers. Blank means no such offer is eligible. Pass leaves the original passive state or rejects active spending.

| case | cut | Forest | prob | freq | value112 | action | choice | tight | bonus | retention | Ten | Twenty | Taper |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Risk | 336 | 0.2488 | 0.2913 | 13 | 350.5200 | Percentage | Ten | Pass | Twenty | Ten | 0.8785 | 0.2044 | -0.3326 |
| Monitor | 336 | 0.0131 | 0.3775 | 17 | 326.5900 | Monitor | Pass | Pass | Pass | Pass | — | — | — |
| Repeat | 280 | 0.0027 | 0.7747 | 33 | 1068.2500 | Reminder | Reminder | Pass | Reminder | Pass | — | — | — |
| Cost | 392 | 0.2328 | 0.3933 | 5 | 140.2800 | Percentage | Pass | Pass | Pass | Ten | -0.2000 | -0.9014 | -1.4521 |
| Rate | 448 | 0.1384 | 0.3785 | 9 | 337.2500 | Percentage | Ten | Pass | Twenty | Ten | 0.5494 | -0.3874 | -1.0558 |
| Review | 392 | 0.4718 | 0.5573 | 12 | 226.1300 | Percentage | Ten | Pass | Twenty | Ten | 0.4595 | -0.0116 | -0.4471 |
| Trade | 504 | 0.0173 | 0.8282 | 12 | 194.2200 | Product | Pass | Pass | Pass | Product | — | — | — |

## 10. Interpretation and handover

* Risk has 13 visit dates and 350.52 in sales. The reference permits 10% while scarce resources favour other candidates.
* Monitor remains under observation even with unused budget. Resources cannot create eligibility.
* Repeat has a 0.775 repeat forecast and receives a proposed reminder. The forecast supports timing only.
* Cost shows why a 0.233 nonreturn estimate alone is insufficient. Even 10% has negative model contribution. A pure retention objective still permits it.
* Rate changes from 10% to 20% only when the stronger offer is given additional assumed effectiveness.
* Review has a positive single-window result and a negative taper result. Reassess at day 14 and require verified termination. No evidence proves a second subsidy is needed.
* Trade is a product opportunity selected under the retention objective while the contribution portfolio favours other decisions.

Local selected.csv retains Phase 10 provenance and adds instrument, booked slots, duration, eligible spend, reserve in cents, expected cost, assumed delta and contribution fields. Original action is the candidate, instrument is the simulated selection. Join back by cut and h for passes. All monetary table outputs are in CU except the row-level reserve. assumptions.csv records portfolio configurations. Keep household data local.

The solver can enforce the assumed constraints. It cannot identify the commercial inputs. Obtain verified margins, contractual caps, funding, opt-in and contact logs before any operational trial. Test incremental response with a randomised holdout, including nonredeemers, tracking displacement, repeated exposure and longer-term outcomes. No universal strategy follows from these scenarios. Phase 12 has not started.

## Reproduction checks and sample allocations

All 82 checks from the original Phase 11 submission and two review regressions passed. The review replay reproduced all 13 CSV files byte for byte against commit 126ca63, including assumptions, selected decisions and all reported tables. Only the presentation of the budget comparison changed. The 60 labelled portfolio runs include matched controls and repeated reference settings. The separate offer illustrations price the full candidate cohort without applying a spending ceiling.

Below are the middle observations by historical sales within each selected instrument, using household and date to break ties. The reserve column converts cents to CU. The decision code retains all historical fields locally. These anonymised extracts include no household identifiers.

| Day | Phase 10 action | Instrument | Prior sales | Reserve CU | Expected cost CU | Assumed delta | Break-even delta | Net CU |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 280 | Category | Category | 525.75 | 0.20 | 0.2000 | 0.0060 | 0.0030 | 0.1943 |
| 392 | Product | Product | 909.64 | 0.20 | 0.2000 | 0.0060 | 0.0018 | 0.4822 |
| 448 | Reengage | Reengage | 333.31 | 0.20 | 0.2000 | 0.0100 | 0.0048 | 0.2166 |
| 504 | Reminder | Reminder | 969.63 | 0.20 | 0.2000 | 0.0040 | 0.0017 | 0.2848 |
| 336 | Percentage | Ten | 350.52 | 2.90 | 0.8741 | 0.0400 | 0.0199 | 0.8785 |
