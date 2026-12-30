# Boomerang · Nine-minute presentation

Open the [executed notebook](notebooks/13_Boomerang_Submission.ipynb) before speaking. Use the saved figures. Keep the [audit](FINAL_AUDIT.md) nearby for denominator and reproducibility questions. Hosted Colab remains pending.

| Time | Show | Talking points |
|---|---|---|
| 0:00–0:40 | Opening question | “If I flag 391 customers and 309 still shop, should I send 391 discounts?” Clarify these are household dates. Separate the ranking problem from the spending decision. |
| 0:40–1:25 | Figure 1 | Grocery shopping repeats. The median completed gap is four days but some shoppers return after four weeks. Explain why the eight-date rule excludes many lapses. |
| 1:25–2:15 | Figure 2 | Point to the last history day and first outcome day. Four visits in 112 days and prior observation by the window start define eligibility. Predict no visit for 56 days. The last recovery outcome matures on day 711. |
| 2:15–3:10 | Figure 3 | Start with RFM. Explain frequency, gaps, spend and 57 raw signals. Five expanding folds give the forest a modest recall lead. Frequency matters across dates. Shuffling promotions sometimes improves AP. |
| 3:10–4:05 | Figure 7, top panels | At the same 391 slots the forest found 82 lapses and RFM 74. Point at the zero line. The interval spans −1.28 to +12.03 points. Keep RFM as a fallback. |
| 4:05–4:55 | Figure 4 | Trace category loss despite continued shopping, a coming repeat and an uncertain recovery. A household can receive a suggestion without being at high lapse risk. |
| 4:55–6:10 | Cases A, B and C | Compare the two day-392 decisions below. Then show how yogurt timing supports a suggestion with 0.22% overall risk. A proposal still needs consent and budget. |
| 6:10–7:25 | Figure 6 | Zero effect costs 296.21 CU at fixed development allocation. Passing costs zero. Explain full reserve versus expected redemption and why the 300 CU scenario also changes capacity. |
| 7:25–8:20 | Figure 7 and scenario table | Show 531/637 versus 531/608. Historical promotions and natural return prevent causal attribution. The final population-normalised scenario spends an expected 116.45 CU for hypothetical net 220.79 CU. |
| 8:20–9:00 | Conclusion | Recommend a household-randomised trial against usual practice. Measure sustained purchases, margin and contact burden. “We have evidence about who may leave. We still need experimental evidence about whom we can help.” |

## Rehearse the decision

Ask the audience to choose between A and B before showing the actions. A went from four visits to one, with 37 days of silence, sales of 101.43 and 36.36% adjusted lines. A qualifies for review of a hypothetical percentage offer. B went from five visits to three, with 41 days of silence. B has 63.89% adjusted lines and sales of 91.04. The adjustment veto takes precedence and the value threshold also fails. Monitoring preserves the warning.

For seven minutes, shorten the model discussion and show A and B only. Keep the uncertainty interval and zero-effect result. For ten minutes, add case E and explain why its day-368 recovery score is still applicable at day 392.
