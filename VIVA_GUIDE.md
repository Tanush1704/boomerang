# Boomerang · Viva questions and answers

## Problem and design

**1. What exactly does the model predict?**

For an eligible household at the close of day t, it estimates the chance of no qualifying panel grocery visit on days t+1 through t+56. It cannot observe competitor purchases.

**2. Why grocery retail?**

Repeated purchases support cadence estimates. Households can also change categories without leaving the retailer, making a single customer-level label insufficient for personalisation.

**3. Why can inactivity be temporary?**

A household may stockpile, travel or shop elsewhere. In development 3.97% of completed grocery gaps exceeded 28 days. Completed gaps omit unresolved endings, so this statistic cannot estimate permanent loss.

**4. Why 56 days?**

The 28-day alert is early enough for review but can capture long ordinary gaps. The chosen horizon allows another four weeks for return and still supports multiple complete development windows. It is an operational choice.

**5. Who qualifies?**

At least four distinct grocery dates in 112 days and a first visit by the window start. A positive-quantity free item counts. Fuel alone does not.

**6. Would stricter eligibility help?**

Eight dates spread over at least three blocks reduced 11,357 observations to 8,670 and 475 positives to 144. It changes the population and would exclude many occasional regulars.

**7. How do you handle censoring?**

A day-56 return counts. The two final snapshots end follow-up at 616 and 672. Another origin at 672 would need day 728. A recovery starting at 655 can just be evaluated through 711.

## Prediction and validation

**8. Why avoid random splitting?**

Random splits could put a household’s later behaviour in training for an earlier decision. Expansion enforces label maturity and matches deployment to established households.

**9. Are households repeated across folds?**

Yes. The goal is future decisions about existing households. IDs are join keys. Repeated observations reduce independent information and motivate household-level resampling.

**10. When can a training row enter a fold?**

When its cutoff plus 56 is no later than the prediction cutoff. At 280 only day 224 is mature. Day 504 labels mature at 560.

**11. Where could preprocessing leak?**

Fitting medians, scaling or dropping constants using all dates would reveal future distributions. The pipeline learns these transforms within the permitted training history.

**12. Why is accuracy inadequate?**

With 164 lapses in 3,918 final rows, predicting return everywhere gives about 95.81% accuracy and zero lapse recall.

**13. Why use top-decile recall?**

Review capacity is scarce. Select 196 and 195 places separately by wave with the frozen tie rule. Recall asks what fraction of all subsequent lapses the queue contains.

**14. How is precision different?**

82/391 flagged rows lapsed, giving 20.97% precision. The same numerator over 164 actual lapses gives 50% recall.

**15. What do AP and ROC area tell us?**

AP averages precision over recall increments and is prevalence-sensitive. ROC area describes positive–negative ranking. Neither by itself specifies the yield of the available queue.

**16. Why choose the forest?**

It can represent interactions and scored 49.04% mean development recall against RFM’s 45.94%. Its 200 trees and minimum leaf size 15 were frozen before the final comparison.

**17. Why retain RFM?**

It needs only recency, visit days and sales. Its coefficient signs are stable across folds. The observed eight additional forest hits do not resolve whether added complexity will pay off elsewhere.

**18. Why do two RFM recall figures appear?**

Averaging 35/80 and 39/84 gives 45.09%. Pooling 74/164 gives 45.12%. The paired endpoint pools counts.

**19. What does an interval crossing zero mean?**

The 95% interval for the forest gain runs from −1.28 to +12.03 percentage points. Both a small disadvantage and a useful advantage remain compatible with these data. This does not prove equivalence.

**20. How was the interval calculated?**

Resample households 1,000 times with seed 42. Keep each household’s rows and both models together. Recompute pooled ratios with fixed queues. This omits refitting and calendar uncertainty.

**21. Does ranking imply calibrated probabilities?**

No. Brier measures squared probability error and ECE uses binned discrepancies. The optional calibrator requires two earlier mature score dates and at least 100 examples of each class. The main forest stayed uncalibrated.

**22. What did the new explanation measure?**

Within each development validation date, shuffle one raw group jointly five times. Compare replayed forest AP before and after. Frequency reduced AP when disturbed in all folds. Correlated variables and unrealistic combinations limit attribution.

**23. Why avoid SHAP here?**

The research question concerns group stability across time and auditable policy decisions. The saved forest, grouped permutations and RFM slopes address these directly. They cannot identify individual causal drivers.

## Personalisation

**24. What counts as partial churn?**

A household buys groceries but avoids an established focal category for 56 days. A complete household lapse has no conditional label. Ranking precedes that observation, so it can consume a slot without a hit.

**25. Why recommend a product to a low-risk household?**

Case C has 0.22% lapse risk but the yogurt item is near its 13-day median interval with a 67.91% repeat forecast. The suggestion is about timing. It may still be redundant.

**26. How does replenishment handle sparse data?**

Try a supported exact item, then a category. A pooled fallback gives context. Personalised timing requires at least five gaps, CV at most one, probability at least 0.50 and timing within 14 days or overdue.

**27. Why withhold an offer from a high-risk shopper?**

Case B exceeds the 60% adjusted-line gate and falls below the 100-unit value floor. Subsidy need is uncertain. The policy monitors despite prolonged silence.

**28. Why can a threshold change increase offers?**

A stricter timing gate can remove a due-repeat conflict that previously prompted monitoring. An otherwise eligible risk case can then reach the offer rule. The rules interact in priority order.

**29. How is recovery dated?**

A return after at least 28 fully absent days anchors the forecast. Case E uses day 368 at day 392, age 24. A score after age 27 is inapplicable. Persistence requires activity in both subsequent 28-day blocks.

**30. What if no recovery score exists?**

Keep the observed recent return and monitor it. At day 560 all 256 recent episodes preceded forecast coverage. Backfilling from the future would leak information.

**31. Why is abstention different from no action?**

Case F has only four visits and insufficient support. Case H shows current momentum with no warning. One decision reflects limited evidence, the other positive evidence for restraint.

**32. Why are there two quick-return rates?**

In final evaluation 531 contacts had a visit within 14 days. The original timing average excludes 29 missing waits, giving 531/608 or 87.34%. Across all proposals it is 531/637 or 83.36%. The published interval applies only to the first.

**33. Does 78.02% measure all product recommendations?**

No. It is 362/464 confirmed repeats occurring within 14 days. Final aggregate exports lack all exact target counts. Development records separately give 1,014/1,491 across all exact targets.

## Economics and external validity

**34. Can promotions prove incentive dependence?**

No. Assignment, exposure, redemption and adjusted prices differ. Selection, unknown funding and ordinary repurchase confound comparisons. Even the 295 followed redeemed assignments with later adjustments cannot identify withdrawal effects.

**35. How are amounts chosen?**

Compare permitted hypothetical paths including 10%, 20% and tapering under fixed assumptions. Eligible spend is capped at the lower of 80 CU and average sales per visit. An individual’s optimal discount is unknown.

**36. How is a 10% voucher costed?**

For case A, eligible spend is 101.43/5. The model reserves 0.20 plus the full 10% benefit, rounded up to 2.23 CU. At 25% redemption expected spending is approximately 0.71 CU.

**37. What prevents overspending?**

A binary allocation constrains slots and full modelled redemption liability per wave, with at most one path per household date. Guarded adds an expected-spending constraint. Unknown costs can exceed model assumptions.

**38. What happens at zero incremental effect?**

Keeping the reference development choices produces −296.21 CU. Reallocating with known zero benefit allows passing for zero. This illustrates assumption risk.

**39. Does a bigger budget always improve outcomes?**

Additional capacity may go unused when no remaining options have positive modelled contribution. The 300 CU comparison also doubles slots to 500. It cannot isolate budget.

**40. How would you test the policy?**

Randomise households within risk and value strata to usual care, reminders and authorised offers. Track exposure, margin, contamination, contact burden and sustained purchasing. Compare by assignment including nonredeemers. Predefine stopping rules and collect new outcomes.

**41. Was the final period reused to select methods?**

No. Stage A reproduced the fixed pipeline in isolation. Stage B used five saved development folds. The default submission displays published results. Reproduction is a consistency check and provides no new independent evidence.
