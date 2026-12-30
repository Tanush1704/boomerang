# Development archive · Phases 1–11

For the academic submission use [the current README](README.md). This archive preserves development decisions and the original pre-evaluation boundaries. Run notebook 12 after 01–11 and before full discovery to provide verified Phase 12 outputs. Full discovery now includes seven additional submission tests, bringing the total to 91. The 84 checks below describe the baseline at protocol freeze.

# Boomerang — Adaptive Customer Retention Engine

Boomerang investigates two grocery retail decisions. Which regular households are likely to stop shopping? When is a reminder, targeted incentive or no action economically justified? Phase 6 compares historical baselines and calibrated models. Later phases will assess retention strategies under explicit cost and response assumptions.

**Phase 1 audit.** [The audit notebook](notebooks/01_Data_Audit.ipynb) checks whether the data support these questions. See the [verified findings and review questions](PHASE_1.md). [PROJECT_SPEC.md](PROJECT_SPEC.md) contains the original brief, including the preliminary counts.

## Phase 2 preparation

See the [executed preparation notebook](notebooks/02_Data_Preparation.ipynb), [results](PHASE_2.md), [decision log](PREPARATION_DECISIONS.md) and [data dictionary](DATA_DICTIONARY.md).

## Phase 3 exploration

[Findings and recommendations](PHASE_3.md) · [Executed notebook](notebooks/03_Exploratory_Data_Analysis.ipynb). The exploratory period ends at day 560. Days 561–711 are reserved. Use existing verified Phase 2 tables when available. Notebook 03 checks the archive fingerprint, manifest grains and counts and reads the prepared files without modifying them.

## Phase 4 eligibility and churn definition

[Recommendations](PHASE_4.md) · [Executed notebook](notebooks/04_Churn_Definition.ipynb). Reuse the Phase 2 archive and outputs. Both analysis notebooks use development days only for behavioural outcomes.

## Phase 5 features

[Feature dictionary and temporal safeguards](PHASE_5.md) · [Executed notebook](notebooks/05_Feature_Engineering.ipynb). Reuse the Phase 2 release. The two generated Parquet files in `data/features/` contain raw X and separate y keyed by (cut, h). Fit preprocessing separately within each chronological fold.

## Phase 6 development modelling

[Report and selection rationale](PHASE_6.md) · [Executed notebook](notebooks/06_Churn_Modeling.ipynb) · [Fold results](PHASE_6_FOLDS.md)

The development experiment uses only the two Phase 5 matrices. It scores five chronological folds, compares fixed outreach budgets and saves local predictions, fitted fold artifacts and aggregate diagnostics under `data/phase6/`. The reserved period stays locked. Do not load untrusted joblib artifacts.

## Phase 7 partial churn

[Report and anonymised examples](PHASE_7.md) · [Executed notebook](notebooks/07_Partial_Churn.ipynb) · [Category analysis](partial_churn.py)

Use notebook 07 for historical household–category risk conditional on continued grocery shopping. Reuse `data/processed/lines.parquet`, `data/features/y.parquet` and the unmodified `data/phase6/development.csv`. The household overlay uses the existing Phase 6 forest, with RFM logistic retained as fallback and ForestCore as sensitivity. The category model has its own ranking. Recreate missing inputs with 02, 05 and 06 in order as needed. No final-period scoring. Local scores and summaries go under ignored `data/phase7/`.

## Phase 8 replenishment intelligence

[Report and anonymised cases](PHASE_8.md) · [Executed notebook](notebooks/08_Replenishment_Intelligence.ipynb) · [Forecasts and evaluation](replenishment.py)

To reproduce only Phase 8, reuse the verified `data/processed/lines.parquet`, `data/phase6/development.csv` and `data/phase7/scores.csv` from the same release. Restore missing inputs with notebooks 02, 05, 06 and 07 as needed. The earlier model outputs are used only for the interaction analysis. From the repository root, activate the environment below and run the 08 command alone. Local aggregate tables and the comparison plot go to `data/phase8/`. The comparison uses repeated household decisions through day 504 and follow-up of at most 28 days.

## Phase 9 incentive dependency and sustainable recovery

The [executed notebook](notebooks/09_Incentive_Dependency.ipynb) and [report](PHASE_9.md) compare post-lapse purchasing with shopping after campaign end. History alone predicted continued shopping more accurately than history with adjustment features. These development results cannot identify incentive effects or optimal discount schedules.

Run [the implementation](incentive_dependency.py) through notebook 09 with the prepared tables in `data/processed`, `data/phase6/development.csv`, `data/phase7/scores.csv` and `data/phase8/fallback.csv`. Restore missing outputs from the earlier notebooks in order. Without the optional local `data/phase9/routes.csv` cache, 09 replays the chronological Phase 8 predictions. Use a fresh cache if inputs change. Keep generated household records local.

## Phase 10 personalised recommendations

The [executed notebook](notebooks/10_Retention_Recommendation.ipynb) compares six candidate policies on the same development population. See the [report and decision schema](PHASE_10.md), [engine](retention_recommendation.py) and [tests](test_retention_recommendation.py). All benefits and lifecycle schedules are hypothetical. No offers are sent.

Use the Phase 9 inputs above. The first run reconstructs the Phase 8 hierarchy with product identifiers and caches it in `data/phase10/routes.csv`. Allow several minutes and several GB of memory. Regenerate both Phase 9 and 10 route caches if upstream forecasts change. Phase 9 recovery scores are replayed chronologically. Keep `data/phase10/decisions.csv` local. Aggregate audits, anonymised examples and a distribution chart are written alongside it. Run from the repository root using the pinned environment.

## Phase 11 business and budget optimisation

The [executed notebook](notebooks/11_Business_Optimisation.ipynb) compares allocations under explicit cost, response, budget and capacity scenarios. See the [economic assumptions and results](PHASE_11.md), [solver](business_optimisation.py) and [tests](test_business_optimisation.py). No scenario estimates causal uplift or realised profit.

Retain the prepared tables and regenerate `data/phase10/decisions.csv` with the corrected notebook 10 on this branch. Use the existing pinned SciPy environment. Notebook 11 writes local assumptions, comparison tables, charts and the reference portfolio to `data/phase11/`. Keep selected household records local. To try another declared scenario from the repository root run

```python
import business_optimisation as bo

decisions = bo.load()
scenario = bo.Scenario(budget=50, normalised=True, capacity=200, weight=0.5)
portfolio = bo.allocate(decisions, scenario)
print(bo.metrics(decisions, portfolio, scenario))
```

Budget is per date in currency units or, with normalisation, per thousand eligible decisions. Row-level reserve is in cents. Every policy must cover full modelled redemption liability within the wave budget. The conservative policy separately caps expected spending at 25% by default. Actual spending and losses can exceed that expected-spending ceiling. The highest-budget comparison changes both budget and capacity to 300 CU and 500 slots per wave, so it cannot isolate the budget effect. The solver permits no contact. Use `menu=()` to exclude monetary offers. Free delivery, fixed value, cashback and membership need explicit menu inclusion and an `extra_delta` scenario.

## Fresh Google Colab runtime

Use Python 3.12 where available. Open the notebooks and download the supporting files from the **same revision**. Opening a notebook in Colab does not transfer the rest of the repository.

1. Download the original [Complete Journey ZIP](https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey). Keep it compressed. For release validation use the audited ZIP with SHA-256 `8def7216cb77b52fc0b013d4673cd1c890fc405594177bd833989d37f6dc0a86`. A repacked or newer release may have different bytes.
2. In Colab choose **File → Upload notebook** and select `notebooks/01_Data_Audit.ipynb`. In the Files pane upload `audit.py`, `prepare.py`, `requirements-colab.txt` and the ZIP named `thecompletejourney.zip` to the runtime working directory (normally `/content`). Wait for uploads to finish. Notebook 01 requires only `audit.py` among the source modules. Notebook 02 needs both. No Drive mount or Kaggle credentials are needed for this route.
3. The first code cell of each notebook installs the analysis packages using the command below. To install separately, run it in a Colab code cell before importing modules. If Colab requests a session restart, restart, check the files are still present and rerun from the first cell. Colab supplies its own IPython and kernel.

   ```python
   %pip install -q -r requirements-colab.txt
   ```

4. Select **Runtime → Run all** for notebook 01. Check that CRC verification succeeds and benchmark differences are zero. Leave `ALLOW_KAGGLE = False` to use only the uploaded ZIP. The optional KaggleHub path in 01 alone does not supply the ZIP required by 02.
5. Open `notebooks/02_Data_Preparation.ipynb`. Repeat the file upload and installation in its runtime if it is separate. Select **Run all**. Notebook 02 independently reads the ZIP, performs reconciliation and writes all 13 Parquet files plus `manifest.json` to `data/processed/`. To regenerate them rerun 02 from the start with the original archive. Existing generated files are replaced. Use outputs only after successful completion.
6. Upload `eda.py` beside the preparation modules. Open `03_Exploratory_Data_Analysis.ipynb` and run all cells with the same files as 02, including the archive. If using another runtime, restore the whole `data/processed/` directory with its manifest and all 13 tables, or regenerate them via 02.
7. Add `churn.py` to the same files as Phase 3 and run `04_Churn_Definition.ipynb` in order. No Phase 3 runtime state is needed.
8. Upload `features.py` alongside the Phase 4 modules and run `05_Feature_Engineering.ipynb` with the same ZIP and prepared files. The notebook independently verifies the approved labels.
9. For Phase 6 upload `modeling.py`, `evaluation.py` and `test_modeling.py` alongside the modules above. Keep `data/features/X.parquet` and `data/features/y.parquet` from 05. Run `06_Churn_Modeling.ipynb` from the same working directory. Hosted execution remains unverified.
10. For Phase 7 upload `partial_churn.py` and `test_partial_churn.py` beside all earlier modules including modelling and evaluation. Preserve the directory structure above and run all cells of `07_Partial_Churn.ipynb` in order. Download any local outputs before ending the session.
11. For Phase 8 add `replenishment.py` and `test_replenishment.py` beside the earlier modules and preserve the three files listed above. Run all cells of `08_Replenishment_Intelligence.ipynb` in order. Use a CPU runtime with several GB of free memory.
12. Upload `incentive_dependency.py` and `test_incentive_dependency.py` alongside earlier modules. Keep the inputs listed in Phase 9 above. Run `09_Incentive_Dependency.ipynb` in order in a fresh kernel with the same files.
13. Upload `retention_recommendation.py` and `test_retention_recommendation.py` beside the preceding modules. Keep the Phase 9 inputs. Run `10_Retention_Recommendation.ipynb` in order.
14. Upload `business_optimisation.py` and `test_business_optimisation.py` beside earlier modules. After the corrected notebook 10, run `11_Business_Optimisation.ipynb` in order on a CPU runtime.
15. For full checks upload `test_infrastructure.py`, `test_release.py`, `test_eda.py` `test_churn.py` and `test_features.py` beside the modules in the same runtime as the prepared files. Run this cell so a failed command raises a notebook error. Download any results you need before the runtime expires.

   ```python
   import subprocess
   import sys
   subprocess.run([sys.executable, "-m", "unittest", "discover", "-v"], check=True)
   ```

Allow several GB of scratch space. Colab storage is temporary and package versions, quotas and runtime availability can change. The workflow was exercised in a clean local Python 3.12 environment using Jupyter kernels. Hosted Colab execution has not been verified.

## Local reproduction and validation

From the repository root, use a fresh Python 3.12 environment. The full requirements include the Colab package list plus local notebook execution and format-validation tools.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p data/raw
```

Place the audited ZIP at `data/raw/archive.zip` (preferred) or `thecompletejourney.zip` in the root. Run the notebooks in order. If the verified tables already exist you can run the analysis notebooks and tests without rebuilding. Executed copies go under the ignored `data/` directory.

```bash
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=1800 --output-dir=data notebooks/01_Data_Audit.ipynb notebooks/02_Data_Preparation.ipynb
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=600 --output-dir=data notebooks/03_Exploratory_Data_Analysis.ipynb notebooks/04_Churn_Definition.ipynb notebooks/05_Feature_Engineering.ipynb
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=900 --output-dir=data notebooks/06_Churn_Modeling.ipynb
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=900 --output-dir=data notebooks/07_Partial_Churn.ipynb
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=1200 --output-dir=data notebooks/08_Replenishment_Intelligence.ipynb
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=1200 --output-dir=data notebooks/09_Incentive_Dependency.ipynb
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=1200 --output-dir=data notebooks/10_Retention_Recommendation.ipynb
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=1200 --output-dir=data notebooks/11_Business_Optimisation.ipynb
python -m unittest discover -v
```

| Scope | Command | Requirements |
|---|---|---|
| Infrastructure only | `python -m unittest -v test_infrastructure` | Four checks covering an empty schema, header-only ZIP, duplicate guard and missing-release failure. No dataset needed. |
| Release integration only | `python -m unittest -v test_release` | Five checks using the audited archive, manifest and every Parquet table from 02. |
| Phase 3 | `python -m unittest -v test_eda` | Three boundary checks and two real-data checks require the verified release for the full module. |
| Phase 4 | `python -m unittest -v test_churn` | Four boundary tests and two release checks. |
| Phase 5 | `python -m unittest -v test_features` | Five boundary and leakage checks plus three real-data tests. |
| Phase 6 | `python -m unittest -v test_modeling` | Seven checks requiring the prepared release and the Phase 5 matrices. |
| Phase 7 | `python -m unittest -v test_partial_churn` | Seven category checks. Retain the Phase 6 development scores. |
| Phase 8 | `python -m unittest -v test_replenishment` | Seven checks using the prepared lines and Phase 5 feature keys. |
| Phase 9 | `python -m unittest -v test_incentive_dependency` | Eight recovery, chronology and integration checks with the Phase 9 inputs above. |
| Phase 10 | `python -m unittest -v test_retention_recommendation` | Thirteen checks covering lifecycle, routing, recovery alignment, offer sensitivity and evidence provenance. |
| Phase 11 | `python -m unittest -v test_business_optimisation` | Fourteen checks including accounting, chronology, feasible allocations, enumeration and sensitivity. |
| Full validation | `python -m unittest discover -v` | All 84 development tests must pass with no skips. Missing inputs cause an error and a nonzero exit. |

Infrastructure success alone cannot establish release readiness. For missing or incomplete processed files, restore the original archive and rerun notebook 02. Regenerate missing development matrices with 05 and development predictions with 06 before full validation.

## Roadmap

1. Acquire and audit source data.
2. Prepare data after review of anomalies and table relationships.
3. Explore household behaviour, seasonality and coverage.
4. Define eligibility and compare fixed and personalised inactivity horizons.
5. Build historical features with time cutoffs.
6. Evaluate churn baselines and models chronologically, including calibration and business value.
7. Investigate category disengagement among active households.
8. Validate replenishment timing against future purchases.
9. Examine promotion dependency and sustainable recovery.
10. Compare personalised actions, including monitoring and abstention.
11. Simulate budget constraints and sensitivities to margins and response.
12. Integrate evaluation, ablations and documentation.

Observational campaign data alone cannot establish intervention effects. Later phases depend on evidence from this audit and explicit approval.
