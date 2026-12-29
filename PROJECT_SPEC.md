# Project: Boomerang — Adaptive Customer Retention Engine

Act as the implementation partner for an academic machine learning mini-project. Build a rigorous, reproducible, well-documented system, not a generic churn prediction demonstration.

## 1. Original assignment

The project must fulfil two primary objectives:

- Customer churn prediction: identify regular customers, establish a defensible definition of churn and predict churn probability using historical behaviour.
- Personalised retention recommendations: determine whether a customer needs an intervention, what intervention is appropriate, and whether it is economically worthwhile.

The assignment emphasises exploratory data analysis, feature engineering, experimentation, model comparison, appropriate evaluation metrics and justification of methodological decisions.

These requirements take precedence over additional innovations.

## 2. Confirmed project decisions

- Project name: Boomerang.
- Domain: Grocery retail.
- Dataset: Dunnhumby — The Complete Journey.
- Kaggle source: https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey
- Repository: Tanush1704/boomerang.
- Language: Python.
- Final execution and submission environment: Google Colab.
- Development environment: Codex cloud.
- Use reproducible Jupyter notebooks with reusable Python modules where appropriate.

Google Drive mounting previously failed in Colab due to authentication issues. Implement automatic dataset acquisition through KaggleHub where possible, with a local ZIP fallback. Never commit credentials or large raw datasets.

## 3. Dataset context

A preliminary audit of the downloaded dataset reported:

- 2,500 households.
- 2,595,732 transaction line items.
- 276,484 shopping baskets.
- 711 days of observation.
- 92,353 product records.
- 30 marketing campaigns.
- 7,208 household-campaign records.
- 2,318 coupon redemption records.

Available tables include transactions, products, demographics, campaigns, campaign descriptions, coupons, coupon redemptions and store-level promotional data.

Independently reproduce these findings. Do not assume that the Kaggle distribution necessarily matches every reported statistic.

## 4. Core churn prediction

Investigate:

- Recency, frequency and monetary behaviour.
- Individual purchasing cycles and deviations from historical behaviour.
- Declining purchase frequency and basket value.
- Spending trends and volatility.
- Product and category preferences.
- Customer tenure and loyalty.
- Discount and coupon usage.
- Temporary inactivity and natural return probability.
- Seasonal purchasing patterns.

Determine regular-customer eligibility, observation windows, prediction horizons and churn definitions empirically.

Compare fixed inactivity thresholds with personalised behavioural approaches where feasible.

Use chronological validation, prevent temporal leakage, account for repeated household observations and handle right-censoring appropriately.

Compare multiple suitable ML models against simple baselines. Evaluate discrimination, calibration and business usefulness, not accuracy alone.

## 5. Confirmed innovations

### A. Partial churn detection

Detect category-level disengagement even when a household remains active overall.

Investigate changes in category purchasing frequency, spending and purchasing intervals. Recommend targeted category-level interventions rather than unnecessary store-wide discounts.

Do not claim to observe competitor switching.

### B. Replenishment-aware recommendations

Estimate individual product and category repurchase cycles.

Identify overdue and upcoming purchases and recommend relevant products, reminders or incentives.

Validate predictions against actual future purchasing behaviour.

### C. Incentive dependency and sustainable recovery

Investigate:

- Increasing discounted-purchase share.
- Declining full-price purchasing.
- Purchasing patterns around campaigns.
- Post-promotion inactivity.
- Repeated relapse after interventions.

Distinguish general retail promotions from personalised coupons.

Explore adaptive incentive reduction and sustainable recovery without assuming deliberate manipulation by customers or causal effects unsupported by the data.

### D. Uncertainty-aware decision-making

Account for differences in customer history, prediction reliability and uncertain intervention effectiveness.

Investigate probability calibration, bootstrap-based uncertainty, history sufficiency and sensitivity analysis.

Allow the recommendation engine to abstain, monitor or suggest a low-cost intervention when evidence is insufficient.

### Deferred innovations

Do not independently expand the project into service-failure diagnosis, stockout prediction or causal intervention-window optimisation.

These were discussed as innovations E and F but are currently deferred because of dataset limitations and project scope.

## 6. Personalised retention engine

The eventual system should evaluate:

- No intervention.
- Relevant replenishment reminders.
- Product-specific and category-specific coupons.
- Alternative discount amounts.
- Adaptive discount duration and reduction.
- Customer value.
- Natural return probability.
- Incentive dependency.
- Recommendation uncertainty.
- Sustainable recovery.

Investigate whether stronger initial incentives followed by gradual reduction are preferable to constant incentives.

Do not assume that a 20% discount necessarily creates more incremental profit than a 10% discount.

Separate observed historical associations from hypothetical intervention effects. Where causal evidence is unavailable, use transparent assumptions and explicitly labelled simulations.

## 7. Business optimisation

Eventually evaluate retention strategies under different budget constraints and business objectives.

Consider incremental expected contribution, intervention costs, customer value, budget allocation and long-term retention.

Define budget scenarios relative to eligible customers, expected intervention costs and available resources rather than arbitrary company-size labels.

Explore the trade-off between short-term profitability and longer-term retention.

Profit margins and counterfactual intervention responses are not directly observed. Use clearly documented assumptions and sensitivity analysis.

## 8. Development principles

- Preserve original source data.
- Prioritise methodological correctness over impressive-looking results.
- Never fabricate data, experiment outputs or model performance.
- Prevent data leakage.
- Use reproducible random seeds.
- Document important assumptions and limitations.
- Explain why each method is used.
- Compare against meaningful baselines.
- Avoid unnecessary complexity and forced innovations.
- Keep notebooks readable and suitable for academic submission.
- Ensure compatibility with Google Colab.
- Do not build a dashboard or frontend until the analytical system is validated.

Use the following notebook structure:

Objective → Methodology → Implementation → Results → Interpretation → Decision.

## 9. Proposed development roadmap

1. Dataset acquisition and audit.
2. Data preparation.
3. Exploratory data analysis.
4. Regular customer and churn definition.
5. Feature engineering.
6. Churn prediction and model evaluation.
7. Partial churn detection.
8. Replenishment intelligence.
9. Incentive dependency analysis.
10. Personalised retention engine.
11. Business and budget optimisation.
12. Integrated evaluation, ablation studies and documentation.

This roadmap may be refined based on empirical findings. Do not implement all phases simultaneously.

## 10. Your immediate task — Phase 1 only

First inspect the existing repository and cloud environment.

Then:

- Establish a clean, minimal repository structure.
- Update README.md with the project objectives and roadmap.
- Create PROJECT_SPEC.md preserving this specification.
- Create appropriate dependency and gitignore files.
- Implement reproducible dataset acquisition with a local ZIP fallback.
- Create notebooks/01_Data_Audit.ipynb.
- Inspect archive contents, file sizes, table schemas and data types.
- Validate missing values, duplicates, keys and table relationships.
- Analyse transaction anomalies and discount accounting conventions.
- Analyse household history, shopping frequency and observation coverage.
- Examine campaign assignment, coupon redemption and promotional data.
- Handle large promotional tables using memory-efficient processing.
- Assess feasibility of the original requirements and innovations A–D.
- Identify unresolved methodological and data-quality questions.

Execute and validate the notebook using real data if available.

If dataset access is blocked, report the exact blocker and provide a reproducible acquisition procedure. Do not fabricate audit results.

At the end, provide:

1. Files created or modified.
2. Tests and notebook execution results.
3. Actual dataset findings.
4. Limitations and unresolved issues.
5. Decisions requiring my review.
6. Recommended next steps.

Stop after Phase 1. Do not begin data cleaning, feature engineering, model training or later implementation phases without approval.