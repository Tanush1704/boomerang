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
