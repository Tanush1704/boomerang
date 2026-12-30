# Phase 13 · Academic submission and verification

**Stages A–D are complete locally. Hosted Google Colab verification is pending.** The primary submission is [Notebook 13](notebooks/13_Boomerang_Submission.ipynb). The [executive summary](EXECUTIVE_SUMMARY.md) gives a three-minute overview.

## Submission instructions

1. Read the saved notebook outputs or use the [README Colab link](README.md) on a fresh CPU runtime. If the link fails, download Notebook 13 and choose **File → Upload notebook**.
2. Leave `REPRODUCE = False` and select **Runtime → Run all**. Review fetches a pinned public checkout. It uses published results without requiring the ZIP, fitting models or evaluating the holdout.
3. Confirm seven figures, eight customer cards and the review-complete message. Save a copy before disconnecting. Start from the first cell after a reset.
4. For independent reproduction only, use the notebook appendix with the original ZIP and explicit opt-in. Keep the resulting workspace private.

## Verification and limitations

The [final audit](FINAL_AUDIT.md) records 102 passing local tests, 36 unchanged frozen checksums and 30 unchanged Phase 12 file hashes. All 11 code cells ran locally in review mode. The separate Stage A reproduction matched all seven tables within the original tolerances. Some rebuilt files differ at byte level.

Hosted installation, dataset acquisition, Drive, upload and runtime recovery remain unverified. Development explanations are exploratory. The forest’s recall advantage over RFM remains uncertain. Financial allocations depend on hypothetical responses and costs.

## Stage A · Compatibility and isolated reproduction

The [launcher](submission_setup.py) uses a verified uv bootstrap, managed Python 3.12.14 and [28 pinned package versions](requirements-submission.lock). The [compatibility notebook](notebooks/13A_Colab_Check.ipynb) tests installation without research data. Its single cell fetches launcher revision `69ae133f57b0ff7430127cbf09c4fc22411b1b64`. A successful diagnostic prints **SETUP OK** and **COMPATIBILITY CHECK PASSED**.

## Stage B · Development explanations

Run `python submission_insights.py` from the repository root after generating the trusted development artifacts described in [DEVELOPMENT.md](DEVELOPMENT.md). This regenerates two small, public summaries. No Phase 12 decisions, models or outcome files enter this script.

* The script replays the existing Phase 10 policy on all 9,581 as-of inputs, checking keys, action, reason, alternative and review date. It reads forecast dates from the corrected decision export. It selects one distinct household for each case in notebook order, nearest the within-pool median forest score except for the same-day risk match in B. Ties resolve by cutoff then internal key. The export excludes keys, exact item identifiers and subsequent outcomes. Case labels do not represent a random sample.
* It replays each saved Phase 6 forest with its original training medians, flags and column order and checks the scores against the development decisions. For each of seven mutually exclusive families, use the same five within-date row permutations (sequential generator seeded 42). Raw values and their missing patterns move together. No refit, calibration, threshold change or new selection follows. The logistic slopes are from the RFM pipeline after standardisation.
* Average precision loss is measured in percentage points. Frequency (visit and basket counts) helped on all five dates. A loss below zero can reflect unstable associations or sampling noise. Simultaneously disturbing correlated columns across families could produce different conclusions. The individual reasons explain the policy, not a decomposition of the forest's prediction.

## Stage C · Academic submission

[Notebook 13](notebooks/13_Boomerang_Submission.ipynb) is the primary entrypoint. The Stage A notebook above only checks compatibility. Notebook 13 reads the verified research and development summaries at commit `56246378ac2123df28778e0262f1f9c10e0851fc`. The normal run displays previously published metrics, eight illustrative development decisions and seven figures. No locally generated data directory is required. The appendix calls the Stage A launcher only with explicit opt-in.

Business panels reuse the Phase 11 response, offers, objectives and baseline exports. The 300 CU experiment changes capacity and is excluded from the constant-capacity plot. Costs and behavioural effects remain hypothetical. The [executive summary](EXECUTIVE_SUMMARY.md) and [README](README.md) provide shorter routes through the evidence.

## Stage D · Defence and review

Use the [nine-minute presentation](PRESENTATION_GUIDE.md) with the executed notebook and rehearse with the [viva guide](VIVA_GUIDE.md). The [audit](FINAL_AUDIT.md) separates original execution, mechanical reproduction and exploratory results.

## Appendix · Launcher instructions

### Two execution modes

From the repository root with Python 3.11 or later, the default is read-only review of published results. It uses only the standard library and checks the reference digest.

```bash
python3 submission_setup.py
```

On Linux x86-64, `python3 submission_setup.py --check` additionally tests installation without data. For an independent, explicit reproduction only, supply the original unmodified ZIP. This command performs preparation, training and frozen evaluation in a separate temporary workspace.

```bash
python3 submission_setup.py --reproduce /path/to/archive.zip
```

The launcher never resumes from a model cache. The printed workspace contains sensitive files after reproduction. Keep it private and discard it when verification is complete. Never replace the authoritative archive with rebuilt files.

### Optional reproduction from the Stage A diagnostic

Only for someone deliberately reproducing the study, use a separate cell after the compatibility check. Choose one source and retain the original ZIP outside the runtime. The automatic option attempts the public Kaggle download. On failure or a checksum mismatch choose upload or Drive and retry. These hosted input paths await verification.

```python
import urllib.request
source = "upload"  # upload, drive or automatic
archive = project / "input.zip"
if source == "drive":
    from google.colab import drive
    drive.mount("/content/drive")
    archive = Path("/content/drive/MyDrive/Boomerang/archive.zip")
elif source == "upload":
    from google.colab import files
    uploads = files.upload()
    if len(uploads) != 1:
        raise ValueError("Choose one original archive")
    archive.write_bytes(next(iter(uploads.values())))
    del uploads
elif source == "automatic":
    urllib.request.urlretrieve("https://www.kaggle.com/api/v1/datasets/download/frtgnn/dunnhumby-the-complete-journey", archive)
else:
    raise ValueError("Unknown source")
run(sys.executable, "submission_setup.py", "--reproduce", str(archive))
```

A successful reproduction prints **REPRODUCTION OK**. This checks seven published tables within Phase 12 tolerances. See the audit for non-identical artifact hashes and measured local resource use. No unpacking or repacking is required.
