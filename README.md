# Boomerang — Adaptive Customer Retention Engine

Boomerang investigates two grocery retail decisions. Which regular households are likely to stop shopping? When is a reminder, targeted incentive or no action economically justified? The study will compare historical baselines and calibrated models, then assess retention strategies under explicit cost and response assumptions.

**Phase 1 audit.** [The audit notebook](notebooks/01_Data_Audit.ipynb) checks whether the data support these questions. See the [verified findings and review questions](PHASE_1.md). [PROJECT_SPEC.md](PROJECT_SPEC.md) contains the original brief, including the preliminary counts.

## Phase 2 preparation

See [results](PHASE_2.md), [decision log](PREPARATION_DECISIONS.md) and [data dictionary](DATA_DICTIONARY.md). The [preparation notebook](notebooks/02_Data_Preparation.ipynb) runs independently of notebook 01. Supply the original ZIP, never the extracted tables from a prior run. Use local storage with several GB free. Generated files are regenerated under `data/processed/`. Use them only after the entire run succeeds.

In a fresh Colab session upload the notebook, then place `audit.py`, `prepare.py`, `requirements.txt` and `thecompletejourney.zip` in the runtime working directory before Run all. Download the generated files before disconnecting if needed. No credentials or Drive mount are necessary.

Locally use the Python environment below with `data/raw/archive.zip` and run from the checkout root

```bash
jupyter nbconvert --to notebook --execute notebooks/02_Data_Preparation.ipynb --output-dir=data --ExecutePreprocessor.timeout=1800
python -m unittest -v
```

The release integration checks require the original archive and outputs. They skip when the processed manifest is absent. Counts in those tests are specific to the audited release.

## Run Phase 1 in Google Colab

1. Once these files are on GitHub, open the notebook through Colab's GitHub tab using `Tanush1704/boomerang`. Use a fresh Python runtime. The first cell clones the default branch and installs the audit dependencies. For an unpublished checkout, upload `audit.py` and `requirements.txt` into a folder named `/content/boomerang` in the Files pane and open the notebook via Upload.
2. Upload the original `thecompletejourney.zip` to `/content` before running all cells. Only if you explicitly enable `ALLOW_KAGGLE`, KaggleHub can request [Dunnhumby — The Complete Journey](https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey) when the archive is absent. If required, accept the dataset terms on Kaggle and use KaggleHub's interactive login privately. No Drive mount is needed.
3. For a different filename, download the original ZIP from that page, upload it through Colab's Files pane and set `LOCAL = Path("/content/archive.zip")` using the actual filename. Rerun from the acquisition cell. A local file takes priority. Keep raw files and credentials outside version control.
4. Record the Git revision, package versions, Kaggle version and printed SHA-256 fingerprints. Set `VERSION` to the numeric release for a later KaggleHub run or reuse the same ZIP. Verify hashes before comparing results. KaggleHub normally supplies extracted files, so compressed sizes are available only for ZIP input.

## Run locally or in Codex

From the repository root with Python 3.12 and several GB of free scratch disk, run

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt jupyterlab
python -m unittest -v
jupyter lab notebooks/01_Data_Audit.ipynb
```

For a local archive, place it at `data/raw/archive.zip`. To run headlessly with a separate output file, use

```bash
mkdir -p data
jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=1800 \
  --output-dir=data notebooks/01_Data_Audit.ipynb
```

The audit expects one CSV per stem listed in `audit.FILES`, including nested directories. Inspect the inventory for release differences. Temporary disk tables and exact duplicate checks can require several times the unpacked size. DuckDB's buffer limit excludes some process allocations. If execution stops, restart the kernel before retrying to release scratch resources. Phase 1 unit tests exercise archive handling and SQL against empty schemas.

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
