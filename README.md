# Boomerang
### Predicting grocery nonreturn and choosing when to intervene

[**Open the submission in Colab**](https://colab.research.google.com/github/Tanush1704/boomerang/blob/6d9a5bf3165dc516a21e73fdedd9052fc19f2574/notebooks/13_Boomerang_Submission.ipynb) · [Read the executed notebook](notebooks/13_Boomerang_Submission.ipynb) · [Executive summary](EXECUTIVE_SUMMARY.md)

**A forest found 82 of 164 eight-week grocery lapses in 391 review slots.** A simpler recency, frequency and monetary value model found 74. The paired 95% interval for the difference includes zero. Of the 391 flagged decisions, 309 still had a visit. Who actually benefits from contact remains an open experimental question.

## Start here

1. Read the saved notebook outputs or open Colab on a CPU runtime. Select **Runtime → Run all** with `REPRODUCE = False`. Review uses a public Git checkout and published outputs. No raw dataset, Drive mount or fitting is needed. Hosted Colab verification is pending. If the link fails, download the notebook and use **File → Upload notebook**.
2. Compare cases A and B in section 5. On day 392, A had 20.42% predicted risk and qualified for offer review after 37 silent days. B had 18.87% risk but adjusted lines exceeded 60% and recorded sales fell below the value gate. The policy proposed monitoring.
3. See section 6 for hypothetical costs and section 7 for observed evaluation. Across both waves the population-normalised scenario has **116.45 CU expected spending** and **220.79 CU hypothetical net contribution**. No offers were delivered.

## How the system works

Historical visits → regular-customer eligibility → household lapse, conditional category absence, replenishment and recovery forecasts → evidence checks → contact, monitor, abstain or pass → budget and capacity checks.

The retailer can lose a category while retaining a shopper. It can also suggest a timely item to a low-risk household. The system separates those decisions and preserves missing evidence. Panel absence cannot establish permanent churn, incentive dependence or treatment response.

## Independent reproduction

Use the original [Complete Journey ZIP](https://www.kaggle.com/datasets/frtgnn/dunnhumby-the-complete-journey). If supplied in six parts, concatenate aa through af in order without repacking. The notebook appendix accepts automatic download, upload, Drive or local path. Set the switch to true only for a new isolated frozen reproduction. Save your notebook and ZIP outside Colab before disconnecting. Restart from cell one after reconnection.

From the repository root with Python 3.11+ on Linux x86-64, choose the appropriate command.

```bash
python3 submission_setup.py                           # read published results
python3 submission_setup.py --check                   # isolated compatibility check
python3 submission_setup.py --reproduce /path/to/archive.zip
```

The last command rebuilds in a fresh directory using managed Python 3.12.14 and compares seven tables. Keep temporary data private. The [verification record](FINAL_AUDIT.md) details numerical tolerances, resource use and corrected timing denominators.

## Supporting evidence

- [Assignment](PROJECT_SPEC.md) · [Frozen protocol](FINAL_PROTOCOL.md) · [Configuration](FINAL_CONFIG.json) · [Checksums](FROZEN.sha256) · [Published aggregates](FINAL_RESULTS.json)
- [Original academic report](PHASE_12.md) · [Original execution](notebooks/12_Boomerang.ipynb) · [Development guide](DEVELOPMENT.md) · [Phase 13 methods](PHASE_13.md)
- [Presentation](PRESENTATION_GUIDE.md) · [Viva questions](VIVA_GUIDE.md)
