# Boomerang
### Customer churn prediction and personalised retention in grocery retail

[Open the submission in Google Colab](https://colab.research.google.com/github/Tanush1704/boomerang/blob/d1b15afbc34603b7e084eb5c2102dd5b4c928515/notebooks/12_Boomerang.ipynb) · [Read the executed notebook](notebooks/12_Boomerang.ipynb) · [Final research report](PHASE_12.md)

**The random forest identified 82 of 164 subsequent eight-week lapses in 391 review slots.** A three-variable logistic model identified 74. The paired 95% interval for the recall difference includes zero. Recommendations are offline candidates. Financial results depend on hypothetical effects and costs.

Across both waves the population-normalised scenario has **116.45 CU in expected spending** and **220.79 CU in hypothetical net contribution**. The [report](PHASE_12.md) explains the difference between all proposed contacts and contacts with recorded returns.

## Run the submission

1. Open notebook 12 above on a fresh CPU runtime. The notebook fetches the pinned public code and installs its dependencies. No earlier notebooks are required.
2. Choose automatic download, upload or Drive in the first cell. Use the original [Complete Journey ZIP](https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey). For Drive, save it at `MyDrive/Boomerang/archive.zip`. If you have the six original parts, concatenate aa through af in order without extracting or repacking them.
3. Select **Runtime → Run all**. Allow several GB of temporary space and time for preparation and fitting. After a disconnected runtime, start again from cell one. Save a copy of the executed notebook outside the runtime.

The notebook verifies the archive, prepares 13 tables, trains on development history, writes predictions before evaluating, checks the published aggregates and walks through one anonymised recommendation. An existing completed workspace verifies saved outputs. A fresh workspace reproduces the fixed analysis. No new model selection is performed. Hosted Colab execution was unavailable during verification. Local verification used Python 3.12 and Jupyter.

## Local reproduction

Place the original archive at `data/raw/archive.zip` in a clean checkout and run from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m jupyter nbconvert --execute --to notebook --ExecutePreprocessor.timeout=1800 --output-dir=data notebooks/12_Boomerang.ipynb
python -m unittest -v test_submission
```

Never load another party's local model or prediction cache. For the complete 91-test research suite, also generate the earlier development outputs following [the development guide](DEVELOPMENT.md). Run development notebooks in a separate checkout if preserving the byte-level archive of an original run.

## Evidence and reproducibility

[Assignment](PROJECT_SPEC.md) · [Committed protocol](FINAL_PROTOCOL.md) · [Configuration](FINAL_CONFIG.json) · [Original checksums](FROZEN.sha256) · [Aggregate results](FINAL_RESULTS.json) · [Supporting studies 1–11](DEVELOPMENT.md)

The evaluation was registered at commit `5a98459`. Household decisions are dated 560 and 616, and the latest recovery episode is dated 655. All 56-day outcomes end by day 711. See [the final report](PHASE_12.md) for assumptions, uncertainty and limitations.
