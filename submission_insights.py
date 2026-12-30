"""Exploratory development-only summaries. Run locally with trusted Phase 6/10 artifacts."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score as ap

import modeling as m
import retention_recommendation as policy

FIELDS = """cut freq recent prior recency typical value112 share Forest Logistic cat level
prob elapsed median_gap repeat_gaps cv recovery recovery_prediction_day recovery_age_days
recovery_status action reason alternative review_day review_if""".split()


def cases(d):
    if not d.cut.isin(m.ORIGINS).all() or d.duplicated(policy.KEY).any():
        raise ValueError("Expected unique development decisions")
    masks = [
        d.action.eq("Percentage"),
        d.reason.str.startswith("Frequent adjustments"),
        d.action.eq("Product") & d.Forest.lt(.02),
        d.action.eq("Reengage") & d.recent.gt(0),
        d.reason.eq("Return with uncertain persistence") & d.recovery_applicable,
        d.action.eq("Abstain") & d.freq.eq(4),
        d.action.eq("Monitor") & d.conflict,
        d.reason.eq("Current shopping momentum"),
    ]
    chosen = []
    for mask in masks:
        pool = d[mask & ~d.h.isin([r.h for r in chosen])]
        if len(chosen) == 1:
            pool = pool[pool.cut == chosen[0].cut]
            target = chosen[0].Forest
        else:
            target = pool.Forest.median()
        chosen.append(pool.assign(distance=(pool.Forest-target).abs())
                      .sort_values(["distance","cut","h"]).iloc[0])
    return pd.DataFrame(chosen)[FIELDS].reset_index(drop=True)


def family(name):
    if name in m.MARKETING:
        return "Promotions"
    if name in m.TIMING:
        return "Assortment and timing"
    if "change" in name:
        return "Change"
    if "recency" in name:
        return "Recency"
    if "gap" in name or name == "history_days":
        return "Cadence"
    if name.startswith(("days_", "baskets_")):
        return "Frequency"
    return "Basket and value"


def interpret(d):
    x,y = m.load()
    results = []
    rng = np.random.default_rng(42)
    for t in m.ORIGINS:
        if t+56 > 560:
            raise ValueError("Incomplete development window")
        v = x.loc[[t]]
        labels = y.loc[v.index]
        bundle = joblib.load(m.ROOT / f"fold-{t}.joblib")
        forest = bundle["Forest"]
        assert forest["origin"] == t
        scores = m.predict(forest,v)
        np.testing.assert_allclose(scores,d.set_index(["cut","h"]).loc[v.index,"Forest"])
        base = ap(labels,scores)
        slopes = bundle["RFM"]["model"].steps[-1][1].coef_[0]
        row = dict(day=t, ap=base, rfm=dict(zip(bundle["RFM"]["columns"],slopes.tolist())), drop={})
        orders = [rng.permutation(len(v)) for _ in range(5)]
        for group in sorted(set(map(family,v.columns))):
            fields = [c for c in v if family(c)==group]
            blocks = []
            for order in orders:
                z = v.copy()
                z[fields] = v[fields].iloc[order].to_numpy()
                blocks.append(z)
            pred = m.predict(forest,pd.concat(blocks)).reshape(len(orders),-1)
            row["drop"][group] = [base-ap(labels,p) for p in pred]
        results.append(row)
    return results


if __name__ == "__main__":
    d = policy.decide(pd.read_pickle("data/phase10/x.pkl"))
    saved = pd.read_csv("data/phase10/decisions.csv")
    keys = policy.KEY + ["action","reason","alternative","review_day"]
    pd.testing.assert_frame_equal(d[keys].reset_index(drop=True),saved[keys])
    cards = cases(saved)
    print(cards[["cut","Forest","action","reason"]])
    output = dict(cases=json.loads(cards.to_json(orient="records")), folds=interpret(d))
    Path("development_insights.json").write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")

    # Published development summaries for readers without the local data tree.
    metrics = pd.read_csv("data/phase6/metrics.csv")
    names = ["Alert", "RFM", "Logistic", "Boost", "Forest", "Forest*"]
    means = metrics.groupby("model")[["AP","ROC","P10","R10","Brier","ECE"]].mean().loc[names]
    tables = {"models": means.reset_index(), "actions": d.action.value_counts().rename_axis("action").reset_index(name="n")}
    for name in ["baselines","response","objectives","sensitivity","offers"]:
        fields = {"baselines":["scenario","net"], "objectives":["scenario","net","retained"],
                  "sensitivity":["scenario","net"], "offers":["instrument","required"]}
        frame = pd.read_csv(f"data/phase11/{name}.csv")
        tables[name] = frame[fields.get(name,frame.columns)]
    Path("development_tables.json").write_text(json.dumps(
        {k: v.to_csv(index=False) for k,v in tables.items()},indent=2)+"\n")
