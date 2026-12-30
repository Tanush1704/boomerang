"""Measure already locked predictions. Outputs aggregate data and one anonymous example."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
import audit
import features
import incentive_dependency as rec
import partial_churn as part
import replenishment as rp
import business_optimisation as bo
import retention_recommendation as policy
from evaluation import selected, reliability
from final_scoring import SCENARIOS, sources, lock
from final_training import ROOT


def digest(files):
    return {f.name:audit.digest(f) for f in sorted(files)}


def interval(name,h,numerator,denominator,comparison=None):
    """Paired ratio difference with fixed queues and household-block resampling."""
    values = pd.DataFrame(dict(h=np.asarray(h),num=np.asarray(numerator,dtype=float),
                               den=np.asarray(denominator,dtype=float)))
    if comparison is not None:
        values["ref"] = np.asarray(comparison,dtype=float)
    groups = values.groupby("h").sum().to_numpy()
    rng = np.random.default_rng(42)
    draws = np.array([groups[rng.integers(len(groups),size=len(groups))].sum(axis=0)
                      for _ in range(1000)])
    def stats(col):
        valid = draws[:,1]>0
        if not valid.any():
            return [np.nan]*3
        return [groups[:,col].sum()/groups[:,1].sum(),
                *np.quantile(draws[valid,col]/draws[valid,1],[.025,.975])]
    result = stats(0)
    if comparison is not None:
        draws[:,0] -= draws[:,2]
        groups[:,0] -= groups[:,2]
    return [name,*result,*(stats(0) if comparison is not None else [np.nan]*3)]


def metric(task,t,method,y,p,slots=None,prob=True):
    y,p = np.asarray(y,dtype=float),np.asarray(p,dtype=float)
    ok = np.isfinite(y)
    a,b = y[ok],p[ok]
    row = dict(task=task,cut=t,method=method,candidates=len(y),n=len(a),events=int(a.sum()),
               rate=a.mean(),AP=average_precision_score(a,b),ROC=roc_auc_score(a,b))
    if prob:
        rel = reliability(a,b)
        row.update(mean=b.mean(),Brier=np.mean((a-b)**2),
                   ECE=np.average(abs(rel.predicted-rel.observed),weights=rel.n))
    if slots is not None:
        hits = np.nansum(y[slots])
        row.update(slots=slots.sum(),hits=hits,precision=hits/slots.sum(),recall=hits/a.sum())
    return row


def observed(db,d,t):
    return db.execute("""SELECT k.cut,k.h,min(l.d-k.cut) AS wait,
        min(l.d-k.cut) FILTER(WHERE l.dept=k.dept AND l.cat=k.cat) AS cat_wait,
        min(l.d-k.cut) FILTER(WHERE l.product_id=k.item) AS item_wait
        FROM d k LEFT JOIN l ON k.h=l.h AND l.d>k.cut AND l.d<=k.cut+56
        GROUP BY k.cut,k.h""").df()


def evaluate(folder):
    rows,ci,finance,decisions,comparisons = [],[],[],[],{}
    for t in features.FINAL:
        d = pd.read_pickle(folder/f"decisions{t}")
        with features.connect() as db:
            y = features.outcomes(db,pd.MultiIndex.from_frame(d[rp.HOME]),final=True)
        with rec.connect(through=t+56) as db:
            sources(db,t+56)
            p = pd.read_pickle(folder/f"partial{t}")
            target = part.outcomes(db,pd.MultiIndex.from_frame(p[part.KEY]),t,final=True)
            for name,x,label,methods in [
                    ("Household",d,y,["Forest","RFM","Alert"]),
                    ("Partial",p,target,["Logistic","Recency"])]:
                counts = []
                for k in methods:
                    slot = selected(x[k],10)
                    rows.append(metric(name,t,k,label,x[k],slot,k not in ("Recency","Alert")))
                    counts.append(slot*label.fillna(0).to_numpy())
                comparisons.setdefault(name,[]).append(pd.DataFrame(dict(h=x.h,a=counts[0],
                    b=counts[1],den=label.fillna(0).to_numpy())))
            for level in rp.GRAINS:
                z = pd.read_pickle(folder/f"{level}{t}")
                wait = rp.follow_up(db,z,t,level,final=True)
                for w in rp.WINDOWS:
                    yy = wait.le(w)
                    picked = []
                    for k in [f"logistic{w}","freq"]:
                        slots = rp.ranks(z,z[k])==1
                        rows.append(metric(f"{level}{w}",t,k,yy,z[k],slots,k!="freq"))
                        picked.append(z.loc[slots,["h"]].assign(hit=yy[slots].astype(int)).set_index("h").hit)
                    if w==14:
                        both = pd.concat(picked,axis=1)
                        both.columns = ["a","b"]
                        comparisons.setdefault(level,[]).append(both.reset_index().assign(den=1))
            obs = observed(db,d,t)
        for method in ("Integrated","Reminders","Risk","None"):
            actions = d if method=="Integrated" else policy.decide(d,method,final=True)
            decisions.append(policy.audit(actions,obs))
        for name,s in SCENARIOS.items():
            z = pd.read_pickle(folder/f"{name}{t}")
            finance.append(dict(cut=t,scenario=name,**bo.metrics(d,z,s)))
    for name,frames in comparisons.items():
        a = pd.concat(frames,ignore_index=True)
        ci.append(interval(name,a.h,a.a,a.den,a.b))
    with rec.connect(through=711) as db:
        events = pd.read_pickle(folder/"recovery")
        a = rec.outcomes(db,events,56,final=True)
    if a.sustained.isna().any() or not a.t.between(561,655).all():
        raise ValueError("Invalid follow-up")
    for k in ("recovery","Frequency"):
        rows.append(metric("Recovery","561–655",k,a.sustained,a[k]))
    ci.append(interval("Recovery Brier",a.h,(a.recovery-a.sustained)**2,1,
                       (a.Frequency-a.sustained)**2))
    all_actions = pd.concat(decisions,ignore_index=True)
    integ = all_actions[all_actions.policy=="Integrated"]
    for k in ("contact","abstain","quick","exact","category","partial"):
        ci.append(interval(k,integ.h,integ[k].fillna(0),integ[k].notna()))
    eligible = integ[integ.action.isin(["Product","Category","Reminder"]) & integ.target_cat.notna()]
    example = eligible.sort_values(["cut","h"]).iloc[[0]][["cut","freq","recency","Forest",
        "Logistic","prob","target_cat","target_item","action","reason","alternative","review_if"]]
    return {"performance":pd.DataFrame(rows),
            "intervals":pd.DataFrame(ci,columns=["metric","estimate","low","high","delta","dlo","dhi"]),
            "policies":policy.summary(all_actions,["policy","cut"]).reset_index(),
            "actions":pd.crosstab(integ.cut,integ.action).reset_index(),
            "economics":pd.DataFrame(finance),"example":example,
            "support":pd.DataFrame([dict(households=integ.h.nunique(),recovery_homes=a.h.nunique(),
                recent=integ.t.notna().sum(),dated=integ.recovery.notna().sum())])}


def run(models,root=ROOT):
    folder = root/"locked"
    lock(models,folder)
    signatures = digest(folder.iterdir())
    (root/"predictions.json").write_text(json.dumps(signatures,indent=2))
    tables = evaluate(folder)
    if digest(folder.iterdir())!=signatures:
        raise ValueError("Predictions changed")
    for name,frame in tables.items():
        frame.to_csv(root/(name+".csv"),index=False)
    return tables
