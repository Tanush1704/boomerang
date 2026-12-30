"""Create the final estimators exclusively from the six development snapshots."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

import audit
import features as f
import modeling as home
import partial_churn as part
import replenishment as repeat
import incentive_dependency as rec

ROOT = Path("data/phase12")
SOURCE = Path("data/raw/archive.zip")
SHA = "8def7216cb77b52fc0b013d4673cd1c890fc405594177bd833989d37f6dc0a86"


def logistic(n=1000):
    return make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=n))


def recovery_inputs(x, med, missing):
    a = x[med.index].astype(float)
    return pd.concat([np.arcsinh(a.fillna(med)),
                      a[missing].isna().astype(int).add_suffix("_unknown")], axis=1)


def fit_home(x, y, name):
    a = x[home.SETS[name]]
    med = a.median().dropna()
    missing = a[med.index].isna()
    flags = missing.loc[:,missing.any() & ~missing.T.duplicated()]
    z = pd.concat([a[med.index].fillna(med),flags.astype(float).add_suffix("_missing")],axis=1)
    z = z.loc[:,z.nunique()>1]
    return dict(model=home.estimator(name).fit(z,y),fill=med,columns=list(z))


def bands(x):
    return x.assign(freq_band=np.digitize(x.freq,[2,3,5,8,12]))


@threadpool_limits.wrap(limits=1)
def train():
    if audit.digest(SOURCE)!=SHA:
        raise ValueError("Archive mismatch")
    ROOT.mkdir(parents=True,exist_ok=True)
    x,y = home.load()
    bundle = {k:fit_home(x,y,k) for k in ("Forest","RFM")}
    with part.connect() as db:
        x,y = part.development(db)
    a = x.loc[part.cohorts(x)["established"] & y.notna(),part.FIELDS].dropna(axis=1,how="all")
    bundle["partial"] = make_pipeline(SimpleImputer(strategy="median",add_indicator=True),
                                      logistic()).fit(a,y.loc[a.index])
    with rec.connect() as db:
        events = rec.history(db,rec.episodes(db))
        labels = rec.outcomes(db,events[events.t+56<=560],56)
    if len(labels)!=4976 or labels.sustained.isna().any():
        raise ValueError("Development recovery release changed")
    for key in ("History","Frequency"):
        a = labels[rec.MODELS[key]].astype(float)
        med = a.median().dropna()
        missing = med.index[a[med.index].isna().any()]
        model = logistic().fit(recovery_inputs(a,med,missing),labels.sustained)
        bundle[key] = model,med,missing
    for level in repeat.GRAINS:
        with repeat.connect() as db:
            data = bands(repeat.build(db,level))
        inputs = repeat.inputs(data)
        for w in repeat.WINDOWS:
            bundle[level,w] = logistic(300).fit(inputs,data.wait_days.le(w).astype(int))
        if level=="category":
            target = data.wait_days.le(14).astype(int)
            groups = target.groupby([data[k] for k in ["dept","cat","freq_band"]]).agg(["sum","size"])
            bundle["pool"] = (groups["sum"]+50*target.mean())/(groups["size"]+50),target.mean()
        del data,inputs
    joblib.dump(bundle,ROOT/"frozen.joblib",compress=3)
    return bundle


if __name__=="__main__":
    train()
