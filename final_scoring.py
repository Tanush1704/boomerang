"""Locked inference. No fit, model selection or outcome functions in this module."""
from dataclasses import replace
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

import features
import modeling
import partial_churn as part
import replenishment as rp
import incentive_dependency as rec
import retention_recommendation as policy
import business_optimisation as bo
from evaluation import selected
from final_training import bands, recovery_inputs

SCENARIOS = {
    "Guarded": bo.Scenario(budget=30,capacity=100,margin=.18,conservative=True),
    "Growth": bo.Scenario(),
    "Mixed": bo.Scenario(budget=200,capacity=400,margin=.30,lifetime=1.5,weight=.5),
    "Per thousand": bo.Scenario(budget=50,normalised=True),
    "Retention": bo.Scenario(weight=1),
}


def views(db):
    """Reuse only the bounded grocery lines, after household history is complete."""
    db.execute("ALTER TABLE visits RENAME TO home_visits")
    db.execute("""CREATE VIEW visits AS SELECT h,dept,cat,d,sum(sales)::DOUBLE sales
                  FROM l GROUP BY ALL""")
    db.execute("""CREATE VIEW product AS SELECT h,dept,cat,product_id item,d,
                  sum(quantity)::DOUBLE units FROM source_lines GROUP BY ALL""")
    db.execute("""CREATE VIEW category AS SELECT h,dept,cat,0 item,d,count(*)::DOUBLE units
                  FROM product GROUP BY ALL""")


def sources(db,end):
    if end not in (560,616,672):
        raise ValueError("Unregistered snapshot")
    db.execute(f"""CREATE VIEW source_lines AS SELECT household_key h,department dept,
        commodity_desc cat,product_id,day d,quantity FROM 'data/processed/lines.parquet'
        WHERE day BETWEEN 1 AND {end} AND activity='grocery' AND quantity>0""")
    views(db)


def recovery_predictions(db,models):
    events = rec.episodes(db)
    # Only returns strictly after all training labels matured receive forecasts.
    fresh = events[events.t.between(561,655)]
    if fresh.empty:
        return events[["h","t"]].assign(recovery=np.nan,Frequency=np.nan)
    x = rec.history(db,fresh,final=True)
    for name in ("History","Frequency"):
        model,med,missing = models[name]
        x[name] = model.predict_proba(recovery_inputs(x,med,missing))[:,1]
    return events[["h","t"]].merge(x[["h","t","History","Frequency"]],on=["h","t"],
                                   how="left",validate="1:1").rename(columns={"History":"recovery"})


def repeat_scores(db,t,level,models):
    a = bands(rp.history(db,t,level,final=True))
    for w in rp.WINDOWS:
        a[f"logistic{w}"] = models[level,w].predict_proba(rp.inputs(a))[:,1]
    if level=="category":
        rates,prior = models["pool"]
        a["pooled14"] = a.join(rates.rename("rate"),on=["dept","cat","freq_band"]).rate.fillna(prior)
    return a


def intelligence(models,t):
    if t not in features.FINAL:
        raise ValueError("No complete registered follow-up")
    with features.connect() as db:
        x = features.asof(db,t,final=True)
    risk = x.index.to_frame(index=False).astype("int64")
    for k in ("Forest","RFM"):
        risk[k] = modeling.predict(models[k],x)
    risk["Alert"] = x.recency_112.ge(28).to_numpy(dtype=float)
    risk["high_Forest"] = selected(risk.Forest,10)
    with rec.connect(through=t) as db:
        a = rec.history(db,risk[rp.HOME].assign(t=t+1),final=True)
        a["recency"] -= 1
        last = policy.align_recovery(risk,recovery_predictions(db,models),final=True)
        sources(db,t)
        pairs = part.history(db,t,final=True)
        pairs = pairs[part.cohorts(pairs)["established"]]
        p = part.rules(pairs)[["Recency"]].reset_index()
        model = models["partial"]
        p["Logistic"] = model.predict_proba(pairs[model.feature_names_in_])[:,1]
        p["high_Logistic"] = selected(p.Logistic,10)
        repeats = {k:repeat_scores(db,t,k,models) for k in rp.GRAINS}
    route = rp.hierarchy(repeats["product"],repeats["category"])
    route = route[rp.KEY+["prob","level","cv","elapsed","median_gap","gaps"]]
    route = route.rename(columns={"gaps":"repeat_gaps"})
    d = (risk.merge(route,on=rp.HOME,validate="1:1")
         .merge(p.drop(columns="Recency"),on=rp.GROUP,how="left",validate="m:1")
         .merge(a.drop(columns="t"),on=rp.HOME,validate="1:1")
         .merge(last,on=rp.HOME,validate="1:1"))
    if len(d)!=len(risk):
        raise ValueError("Household mismatch")
    return d,p,repeats


@threadpool_limits.wrap(limits=1)
def lock(models,folder):
    folder.mkdir(parents=True,exist_ok=False)
    for t in features.FINAL:
        x,p,repeats = intelligence(models,t)
        p.to_pickle(folder/f"partial{t}")
        for level,b in repeats.items():
            b[rp.KEY+["freq","logistic7","logistic14","logistic28"]].to_pickle(folder/f"{level}{t}")
        d = policy.decide(x,final=True)
        d.to_pickle(folder/f"decisions{t}")
        for name,cfg in SCENARIOS.items():
            bo.allocate(d,cfg,final=True).to_pickle(folder/f"{name}{t}")
    with rec.connect(through=655) as db:
        a = recovery_predictions(db,models)
        a[a.t.between(561,655)].to_pickle(folder/"recovery")
