# Phase 13 · Final verification audit

**Stages A–D passed local verification. Hosted Google Colab verification remains pending.** The [submission guide](PHASE_13.md) covers the primary notebook, development explanations and presentation materials. The Phase 12 archive remains authoritative.

## Final local verification

The combined local suite passed **102/102 in 132.033 seconds** (91 original and 11 Phase 13). All 36 original checksums and 30 pre-run Phase 12 file hashes passed again after the suite. The only existing file changed from the merged baseline is README.md.

* Stage B regenerated both development summaries twice with no tracked differences. All five baseline AP values matched the Phase 6 export. Mean AP loss in percentage points was 2.077 for frequency, 1.555 for basket and value, 1.376 for cadence, 1.342 for recency, −0.024 for assortment and timing, −0.058 for promotions and −0.425 for change. These are exploratory permutation results. No new model was selected.
* The eight anonymised cases passed order-invariance, future-field exclusion, date and replay checks. No case was selected by later success or failure. The five business summary sources agree with the original development exports.
* The final notebook executed locally via Jupyter nbconvert in default review mode. Eleven code cells completed, including seven rendered images and eight Markdown cards. All 14 notebook schemas and stored outputs passed checks for execution errors. Internal document links resolved. The pinned submission notebook on GitHub matched the executed local blob. The reviewer path used a fresh public checkout. The optional reproduction branch uses the previously tested Stage A launcher. No further frozen evaluation was run in B–D.
* Hosted Google Colab verification remains pending. The primary link now targets notebook 13. The compatibility notebook is a diagnostic only. The new notebook's upload, Drive and automatic acquisition paths have not been exercised on a hosted runtime.

## Stage A · Original compatibility and reproduction evidence

Baseline `95a001477ec28ec8dcea419e92c38fe31c5bf7cb`. The following measurements cover the original compatibility probe, isolated reproduction and development denominator audit. The 91 existing tests and seven initial regression tests below are included in the final 102-test total. No research method changed.

### Compatibility and execution evidence

The original notebook calls the host interpreter's venv module. On local Linux x86-64, Python 3.13.5 reproduced a creation failure with missing ensurepip. The hosted traceback was unavailable, so the exact hosted cause remains open. A successful host venv would also inherit 3.13. The launcher bypasses both dependencies by checking a SHA-256 pinned uv 0.13.9 wheel and requesting a fresh managed CPython 3.12.14, matching the original local interpreter. It requires no host pip or ensurepip.

The lock fixes 28 distribution versions resolved from the existing environment and eight direct research requirements. uv installs binary wheels only, checks dependency compatibility and the launcher verifies every installed version. The lock pins versions, not individual package wheel hashes. A first smoke test used a removed DuckDB relation method. Changing only that probe to fetchall fixed the check.

| Local Linux test | Result | Wall time | Peak child RSS | Retained disk |
|---|---|---:|---:|---:|
| Single notebook cell executed as a Python 3.13.5 script, fresh GitHub checkout | Passed | 31.4 s for setup | 274,608 KiB | 619 MiB |
| Separate empty workspace with original ZIP, no models or prepared tables | Passed | 506.7 s including 29.0 s setup | 2,174,000 KiB | 1.1 GiB |

The machine allowed four CPU cores and 32 GiB RAM. RSS is the largest child measurement, not total system usage. Disk figures exclude temporary extraction peaks. Allow several GiB free. Each invocation creates another directory. The reproduction run preceded a launcher-only resource import relocation and success message clarification. The final pinned code passed the separate compatibility test.

The existing 91 tests passed in 117.282 s. Seven new tests passed separately in 5.564 s. Run `python -m unittest discover -v` in the prepared development workspace. The denominator test requires the trusted local Phase 10 inputs. For a checkout without research data use `python -m unittest test_phase13.Launcher`.

### Frozen research integrity

All 36 original manifest entries and 30 pre-run Phase 12 files passed SHA-256 verification after execution. The original notebooks, reports, evaluation JSON, estimators and code were left in place. The launcher also pins eda.py and submission.py because these runtime inputs are outside the original manifest.

The separate reproduction used the original ZIP and submission.execute() with a new data directory. It prepared 13 tables, rebuilt development features and estimators, fixed predictions and scenario allocations, then evaluated the original windows. No tuning or new outcome analysis was performed.

* All seven CSV tables matched the sealed reference under the existing comparisons (relative tolerance 1e-6, absolute 1e-8). Actions, economics, intervals, policies and support were byte-identical. The largest absolute performance difference was 1.24 × 10⁻¹³ (mean probability, rounded). The example logistic score differed by 1.88 × 10⁻¹⁴. No reported conclusion changed.
* All 19 reproduced prediction and allocation frames matched at the same tolerances. Five matched byte for byte. The rebuilt estimator bundle SHA-256 was `caf7f5c7b016431f0ec37737aa4395fa51f1d7853810c9bbacba01383575e796`. It differs from the original, which remains authoritative.
* The separate workspace matched 27 of 36 original hashes. The bundle and eight processed Parquet files differed. All 13 tables agreed on row counts, sum and XOR of DuckDB row hashes. These are order-independent diagnostics, without a guarantee of identical bytes. Both development matrices matched byte for byte.

### Phase 10 denominator correction · development only

The historical Phase 10 section 4 describes broader denominators than its code uses. In retention_recommendation.audit a nullable waiting time stays missing when compared with 14. Aggregation ignores it. The published rates therefore measure timing among events observed by day 56. The following is a descriptive reconciliation of the original records. It supersedes the denominator wording only.

Replayed all 9,581 unique household dates at 280, 336, 392, 448 and 504. All integrated actions matched decisions.csv. The last follow-up ends on day 560. For each row the numerator counts events by day 14. The last column includes proposals without a matching event by day 56.

| Policy and event | Published conditional fraction | All eligible proposals |
|---|---:|---:|
| Integrated grocery | 1,703/1,936 (87.96%) | 1,703/2,011 (84.68%) |
| Integrated product | 1,014/1,365 (74.29%) | 1,014/1,491 (68.01%) |
| Integrated category fallback | 58/107 (54.21%) | 58/117 (49.57%) |
| Reminder policy grocery | 2,796/3,002 | 2,796/3,023 |
| Reminder policy product | 1,943/2,601 | 1,943/2,808 |
| Reminder policy category fallback | 112/190 | 112/215 |
| Recency grocery | 302/546 | 302/685 |
| Risk grocery | 428/770 | 428/956 |
| Uniform grocery | 7,519/9,201 | 7,519/9,581 |

No-contact rates are undefined. Reengagement uses an explicit event indicator and stays 31/104 at 56 days. Product and category denominators include eligible targeted reminders. These figures describe historical shopping and give no estimate of incremental response. Phase 12 retains its separate published correction of 531/608 versus 531/637. Development denominators cannot fill missing final target counts.

### Technical boundaries

Reviewed the separate source and outcome filters, one-to-one household and many-to-one category joins, mature training labels, chronological calibration checks, fixed review slots, paired uncertainty and scenario caps alongside the existing tests. Household origins 560 and 616 have full follow-up. Recovery anchors stop at 655. Costs and incremental effects remain hypothetical. No tracked dataset, estimator or private credential file was needed by the launcher. The archive and locally generated caches should stay private.

Hosted Colab and the Kaggle endpoint were blocked by proxy CONNECT 403, including retries. The Google Drive mount, upload widget, hosted downloads, rendering, runtime reset and full hosted run remain unverified. The successful clean local run used the original ZIP. The old notebook retains its original setup for archival fidelity.
