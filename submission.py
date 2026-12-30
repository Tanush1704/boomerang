"""Submission orchestration and reporting. All statistical code is in the frozen commit."""
from io import StringIO
from pathlib import Path
import json
import numpy as np
import pandas as pd

import audit
import features
import prepare
from final_training import ROOT, SOURCE, SHA, train
import final_evaluation as evaluation
from final_scoring import SCENARIOS


def verify_protocol():
    for line in Path("FROZEN.sha256").read_text().splitlines():
        expected,filename = line.split("  ")
        if not filename.startswith("data/") and audit.digest(Path(filename))!=expected:
            raise ValueError(f"Frozen source changed: {filename}")
    if audit.digest(SOURCE)!=SHA:
        raise ValueError("Use the verified original archive.zip")


def rebuild():
    """Fresh runtime path. Mechanical preparation precedes development-only training."""
    verify_protocol()
    if (ROOT/"locked").exists():
        raise FileExistsError("Use the saved predictions for this evaluation")
    prepare.build(SOURCE)
    with features.connect() as db:
        x,y = features.development(db)
        features.save(db,x,y)
    return train()


def read_table(source):
    return pd.read_csv(source,keep_default_na=False,na_values=[""])


def reference():
    record = json.loads(Path("FINAL_RESULTS.json").read_text())
    return {k:read_table(StringIO(v)) for k,v in record["tables"].items()}


def verify_results(root=ROOT):
    """Never feed these post-evaluation checks back into the scoring path."""
    signatures = json.loads((root/"predictions.json").read_text())
    if signatures!=evaluation.digest((root/"locked").iterdir()):
        raise ValueError("Locked prediction file changed")
    expected = reference()
    results = {}
    for k,frame in expected.items():
        actual = read_table(root/(k+".csv"))
        pd.testing.assert_frame_equal(actual,frame,check_exact=False,rtol=1e-6,atol=1e-8)
        results[k] = actual
    return results


def execute():
    verify_protocol()
    if not (ROOT/"locked").exists():
        models = rebuild()
        evaluation.run(models)
    return verify_results()


def intervals(tables):
    # The registered export uses 'category' for two different denominators.
    a = tables["intervals"].copy()
    repeat = a.metric.eq("category") & a.delta.notna()
    targeted = a.metric.eq("category") & a.delta.isna()
    a.loc[repeat,"metric"] = "Category top one"
    a.loc[targeted,"metric"] = "Category contact"
    return a


def example(tables):
    """Display the first eligible recommendation fixed by the registered ordering."""
    row = tables["example"].iloc[0]
    return (f"Day {row.cut} · {row.action} · {row.target_cat} · item {row.target_item:.0f}\n"
            f"{row.freq} visit days in 112 days, last visit {row.recency} days ago. "
            f"Repeat within 14 days {row.prob:.1%}.\n{row.reason}. "
            f"Alternative is {row.alternative.lower()}. {row.review_if}. "
            "No message sent. Incremental response unknown.")


def plot(tables):
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(2,2,figsize=(12,7.8),layout="constrained")
    a,b,c,d = axes.ravel()
    blue,green,grey = "#244673","#00796c","#bbcad4"
    p = tables["performance"]
    q = p[p.task.eq("Household")].pivot(index="cut",columns="method",values="hits")
    q[["Forest","RFM","Alert"]].plot.bar(ax=a,rot=0,color=[green,blue,grey])
    a.set(title="Lapses identified at equal 10% capacity",xlabel="Decision day",ylabel="Lapses identified")
    a.legend(title=None,ncol=3,loc="upper left")
    a.set_ylim(0,55)
    z = intervals(tables).iloc[:4]
    b.errorbar(100*z.delta,range(4),xerr=100*np.array([z.delta-z.dlo,z.dhi-z.delta]),
               fmt="o",capsize=4,color=green)
    b.set_yticks(range(4),["Household recall","Partial recall","Product top one","Category top one"])
    b.axvline(0,color=blue,lw=1)
    b.invert_yaxis()
    b.set(title="Paired differences and 95% intervals",xlabel="Model minus baseline in percentage points")
    r = tables["policies"].query("policy=='Integrated'").set_index("cut")
    r[["coverage","abstain","quick"]].rename(columns={"coverage":"Contact","abstain":"Abstain",
        "quick":"By day 14 among 56-day returners"}).mul(100).plot.bar(ax=c,rot=0,color=[green,blue,grey])
    c.set(title="Proposals and observed 14-day shopping",xlabel="Decision day",ylabel="Percent",ylim=(0,100))
    c.legend(fontsize=8,loc="upper center",ncol=3)
    c.set_ylim(0,110)
    f = tables["economics"].groupby("scenario")[["budget","reserved","cost"]].sum()
    f.rename(columns={"budget":"Budget","reserved":"Reserve","cost":"Expected cost"}).plot.barh(
        ax=d,color=[grey,blue,green])
    d.set(title="Scenario accounting across both waves",ylabel="",xlabel="Hypothetical currency units")
    d.legend(fontsize=8,loc="lower right")
    for ax in axes.ravel():
        ax.spines[["right","top"]].set_visible(False)
    return fig
