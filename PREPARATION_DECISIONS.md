# Phase 2 decision log

No households, transactions, baskets, products, assignments or redemption events were excluded. The release-specific counts below are diagnostics. No scoring or training population has been chosen.

## Activity and exception rules

| Department interpretation | Lines | Above department review limit |
|---|---:|---:|
| Grocery | 2,229,844 | 1,796 |
| KIOSK-GAS fuel | 22,059 | 22 |
| Miscellaneous | 9,218 | 7 |
| Ambiguous or outside core scope | 334,611 | 193 |

- Grocery covers GROCERY, PRODUCE, MEAT-PCKGD, MEAT, DELI, PASTRY, SEAFOOD-PCKGD, SALAD BAR, SEAFOOD, FROZEN GROCERY, DAIRY DELI, MEAT-WHSE, PORK and GRO BAKERY. This is a provisional store department proxy. Household supplies within GROCERY are possible. A food-only taxonomy would require commodity review.
- Miscellaneous covers MISC SALES TRAN, MISC. TRANS. and COUP/STR & MFG. All other departments including DRUG GM, NUTRITION, SPIRITS, services and unknowns are left ambiguous for grocery eligibility. The notebook lists counts for every department.
- 122 baskets contain both grocery and fuel, 21,108 are fuel only and 46,437 have no grocery line. Preserve line-level classes and basket counts separately so a fuel stop need not reset a grocery clock.
- Flag strictly above each department's discrete positive-unit 99.9th percentile for inspection. These 2,018 lines are retained. The full-panel diagnostic tolerates ties and missing positive support. It does not validate units or identify errors. Fuel, weighed goods and miscellaneous quantities are not economically comparable.
- Convert only whitespace-only text to null in product and demographic fields. Exactly 15 blanks each in department, commodity and subcommodity and 30,607 in size. No other conversions there. The 7,839 lines with missing departments remain ambiguous. Keep all 92,353 products. Retain 801 profiles separately so 1,699 households without profiles remain represented.

## Signed amounts and zero cases

Use raw_ fields for original parsed numeric values and the ZIP for exact lexical representation. Each amount is also represented to cents, failing on a difference above 1e-10 in currency units. This tolerance accommodates machine-scale residues only. Differences affect 29 sales amounts and 34 retail adjustments, and neither coupon field. All 29 sales residues become zero. Positive retail entries fall from 36 to 10. Nonzero retail, coupon and matching adjustments affect 1,303,028, 36,422 and 17,449 lines respectively. Adjustment flags overlap.

| Units | Recorded sales at cents | Lines | Treatment |
|---|---|---:|---|
| Positive | Positive | 2,576,815 | Positive-unit sale, payment unknown |
| Positive | Zero with negative adjustment | 3,749 | Possible free item, preserve promotion evidence |
| Positive | Zero without negative adjustment | 702 | Reason unresolved |
| Zero | Positive | 38 | Retain amounts without inventing units |
| Zero | Zero | 14,428 | Keep as activity evidence only pending review |

18,879 cent-zero sales include the 18,850 raw zeros. The 67 raw positive sales with zero units include 29 residues. Of 942 zero-total baskets, 592 have no positive units and 350 have positive units, including 13 with possible free items. Counting all visits, requiring positive units, or requiring positive recorded sales represent different questions. Preserve each option. No per-unit price is computed.

## Linkage and time

- Group 124,548 eligibility rows into 119,384 distinct campaign–coupon–product triples with source multiplicity. The 5,164 excess copies cannot inflate matching. Keep all products per coupon.
- Group promotion pairs by store, product and week. Sorted display:mailer pairs preserve their joint meaning and source multiplicity. No highest-code or missing-as-zero rule. Process the 93 source weeks independently. See the executed notebook for every observed variant count.
- Retain all 2,318 redemptions. At the household-day grain 1,225 have one eligible line, 778 have multiple and 315 have none. Only 1,277 have any eligible line carrying a coupon adjustment. This cannot assign a specific coupon to a sale.
- All 315 had a trip. Of these, 293 show a coupon on some line that day and 22 do not. Of the 293, 186 households bought an eligible product somewhere in the panel and 107 never did. For the 22 the split is 21 and 1. Possible causes include eligibility-list gaps or posting differences. Do not shift dates or infer matches. The ever-observed diagnostic includes future observations and must stay out of predictors.
- Preserve all days 1–711. For 2,485 households the first activity is after day 1. For 2,133 the last precedes day 711. Every household has at least one grocery-classified line. These endpoints do not confirm acquisition or departure. Follow-up beyond day 711 is censored. One campaign extends through day 719. Future eligibility must use only history available at the cutoff. No regularity, exposure, prediction or inactivity window is set.
