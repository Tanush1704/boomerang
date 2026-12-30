# Phase 13 · Stage A only

[Open the single-cell compatibility check in Colab](https://colab.research.google.com/github/Tanush1704/boomerang/blob/b479ccc7faf5b20e88db92f40c4443aa8f0dc635/notebooks/13A_Colab_Check.ipynb) · [Verification and denominator correction](FINAL_AUDIT.md)

Use a fresh CPU runtime. Select **Runtime → Run all**. The cell checks out launcher commit `69ae133f57b0ff7430127cbf09c4fc22411b1b64`, displays archived results, installs the private research environment and checks dependencies. No ZIP or account credentials are needed by the code. Expect **SETUP OK | Python 3.12.14** followed by **COMPATIBILITY CHECK PASSED**. Record the host version and output. Stop there for Stage A compatibility review. After disconnection start from the first cell. If GitHub loading fails, download the notebook from the branch and use **File → Upload notebook**.

## Two execution modes

From the repository root with Python 3.11 or later, the default is read-only review of published results. It uses only the standard library and checks the reference digest.

```bash
python3 submission_setup.py
```

On Linux x86-64, `python3 submission_setup.py --check` additionally tests installation without data. For an independent, explicit reproduction only, supply the original unmodified ZIP. This command performs preparation, training and frozen evaluation in a separate temporary workspace.

```bash
python3 submission_setup.py --reproduce /path/to/archive.zip
```

The launcher never resumes from a model cache. The printed workspace contains sensitive files after reproduction. Keep it private and discard it when verification is complete. Never replace the authoritative archive with rebuilt files.

## Optional hosted reproduction after compatibility approval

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

## Stage B · Development explanations

Run `python submission_insights.py` from the repository root after generating the trusted development artifacts described in [DEVELOPMENT.md](DEVELOPMENT.md). This regenerates two small, public summaries. No Phase 12 decisions, models or outcome files enter this script.

* The script replays the existing Phase 10 policy on all 9,581 as-of inputs, checking keys, action, reason, alternative and review date. It reads forecast dates from the corrected decision export. It selects one distinct household for each case in notebook order, nearest the within-pool median forest score except for the same-day risk match in B. Ties resolve by cutoff then internal key. The export excludes keys, exact item identifiers and subsequent outcomes. Case labels do not represent a random sample.
* It replays each saved Phase 6 forest with its original training medians, flags and column order and checks the scores against the development decisions. For each of seven mutually exclusive families, use the same five within-date row permutations (sequential generator seeded 42). Raw values and their missing patterns move together. No refit, calibration, threshold change or new selection follows. The logistic slopes are from the RFM pipeline after standardisation.
* Average precision loss is measured in percentage points. Frequency (visit and basket counts) helped on all five dates. A loss below zero can reflect unstable associations or sampling noise. Simultaneously disturbing correlated columns across families could produce different conclusions. The individual reasons explain the policy, not a decomposition of the forest's prediction.

## Stage C · Academic submission

[Notebook 13](notebooks/13_Boomerang_Submission.ipynb) is the primary entrypoint. The Stage A notebook above only checks compatibility. Notebook 13 reads the verified research and development summaries at commit `56246378ac2123df28778e0262f1f9c10e0851fc`. The normal run displays previously published metrics, eight illustrative development decisions and seven figures. No locally generated data directory is required. The appendix calls the Stage A launcher only with explicit opt-in.

Business panels reuse the Phase 11 response, offers, objectives and baseline exports. The 300 CU experiment changes capacity and is excluded from the constant-capacity plot. Costs and behavioural effects remain hypothetical. The [executive summary](EXECUTIVE_SUMMARY.md) and [README](README.md) provide shorter routes through the evidence.

## Stage D · Defence and review

Use the [nine-minute presentation](PRESENTATION_GUIDE.md) with the executed notebook and rehearse with the [viva guide](VIVA_GUIDE.md). The [audit](FINAL_AUDIT.md) separates original execution, mechanical reproduction and exploratory results. For hosted verification open the primary notebook via README on a fresh CPU runtime, leave REPRODUCE false, run all cells and confirm seven figures, eight cards and the review-complete message. Record runtime version, warnings and output. Hosted execution remains pending.
