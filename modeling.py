"""Phase 6 expanding-window experiments. Input is the Phase 5 development release only."""
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

import features as f

SEED = 42
ORIGINS = f.churn.CUTS[1:]
ROOT = Path("data/phase6")
RFM = ["recency_112", "days_112", "sales_112"]
MARKETING = [s for s in f.SCHEMA if any(k in s for k in
             ("share", "unadjusted", "campaign", "redemption"))]
TIMING = f.SCHEMA[f.SCHEMA.index("category_count"):f.SCHEMA.index("redemptions_112")]
SUPPORT = ["history_days", "gap_count", "sparse_gaps", "gap_sd", "gap_cv",
           "day_sales_cv_112", "needs_fallback", "no_timing", "unsupported_products"]
BEHAVIOR = [s for s in f.SCHEMA if s not in MARKETING + TIMING]
SETS = {
    "Recency": RFM[:1], "RFM": RFM, "Behavior": BEHAVIOR,
    "+Category": BEHAVIOR + TIMING[:5], "+Timing": BEHAVIOR + TIMING,
    "NoSupport": [s for s in f.SCHEMA if s not in SUPPORT],
    "NoChange": [s for s in f.SCHEMA if "_change_" not in s],
    "ForestCore": BEHAVIOR + TIMING,
    "Logistic": f.SCHEMA, "Forest": f.SCHEMA, "Boost": f.SCHEMA,
}
CALIBRATE = ("RFM", "Logistic", "Forest", "Boost")


def load(root=Path("data/features")):
    def read(name):
        return duckdb.read_parquet(str(root / (name + ".parquet"))).df().set_index(
            f.KEY, verify_integrity=True).sort_index()
    x, labels = read("X"), read("y")
    y = labels["nonreturn56"]
    if (list(x) != f.SCHEMA or list(labels) != ["nonreturn56"]
            or not x.index.equals(y.index) or not y.isin([0, 1]).all()
            or x.shape != (11357, 57) or y.sum() != 475
            or x.index.get_level_values("h").nunique() != 2267
            or set(x.index.get_level_values("cut")) != set(f.churn.CUTS)):
        raise ValueError("Unexpected Phase 5 development release")
    return x, y


def estimator(name):
    if name in ("Forest", "ForestCore"):
        return RandomForestClassifier(n_estimators=200, min_samples_leaf=15,
                                      n_jobs=1, random_state=SEED)
    if name == "Boost":
        return HistGradientBoostingClassifier(max_iter=100, learning_rate=.05,
            max_leaf_nodes=7, min_samples_leaf=30, l2_regularization=2,
            early_stopping=False, random_state=SEED)
    return make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=2000))


def calibrator(history, name, origin):
    """Each row must itself be an earlier out-of-time score with a mature label."""
    if origin not in ORIGINS:
        raise ValueError("Development only")
    if not history:
        return None
    old = pd.concat(history, verify_integrity=True)
    dates = old.index.get_level_values("cut")
    if not dates.isin(ORIGINS).all() or (dates + 56 > origin).any():
        raise ValueError("Immature calibration data")
    if dates.nunique() < 2 or min(old.y.sum(), len(old) - old.y.sum()) < 100:
        return None
    return LogisticRegression(C=1).fit(logit(old[[name]].clip(1e-6, 1-1e-6)), old.y)


def predict(bundle, raw):
    """Replay a local fold artifact with its own Phase 5 medians and flags."""
    a = raw[bundle["fill"].index]
    flags = a.isna().astype(float).add_suffix("_missing")
    z = pd.concat([a.fillna(bundle["fill"]), flags], axis=1)[bundle["columns"]]
    return bundle["model"].predict_proba(z)[:, 1]


def score(x, y, origin, history, output=None):
    if origin not in ORIGINS:
        raise ValueError("Development only")
    train, valid = f.fold(x, origin)
    target = y.loc[train.index]
    out = pd.DataFrame(index=valid.index)
    out["Prior"] = target.mean()
    out["Alert"] = (x.loc[valid.index, "recency_112"] >= 28).astype(float)
    artifacts = {}
    for name, fields in SETS.items():
        # Fit flags separately per subset so no omitted field determines a flag.
        a, b = f.fold(x[fields], origin)
        model = estimator(name).fit(a, target)
        out[name] = model.predict_proba(b)[:, 1]
        bundle = dict(model=model, fill=x.loc[a.index, fields].median().dropna(),
                      columns=list(a), origin=origin)
        if name in CALIBRATE:
            cal = calibrator(history, name, origin)
            bundle["calibrator"] = cal
            if cal is not None:
                out[name + "*"] = cal.predict_proba(logit(out[[name]].clip(1e-6, 1-1e-6)))[:, 1]
        artifacts[name] = bundle
    if output is not None:
        joblib.dump(artifacts, output / f"fold-{origin}.joblib", compress=3)
    corr = train.corr().abs()
    pairs = corr.where(np.triu(np.ones(corr.shape), 1).astype(bool)).stack()
    audit = dict(cut=origin, train=len(train), events=int(target.sum()), valid=len(valid),
                 columns=train.shape[1], correlated=int((pairs >= .9).sum()),
                 rank=np.linalg.matrix_rank(StandardScaler().fit_transform(train)),
                 calibration_rows=sum(map(len, history)),
                 calibration_events=sum(int(h.y.sum()) for h in history))
    return out, audit


@threadpool_limits.wrap(limits=1)
def experiment(x, y, output=ROOT):
    if output is not None:
        output.mkdir(parents=True, exist_ok=True)
    history, audits = [], []
    for t in ORIGINS:
        pred, audit = score(x, y, t, history, output)
        pred["y"] = y.loc[pred.index]  # Reveal only after all predictions are fixed.
        history.append(pred)
        audits.append(audit)
    result = pd.concat(history, verify_integrity=True)
    if output is not None:
        result.to_csv(output / "development.csv")
    return result, pd.DataFrame(audits).set_index("cut")
