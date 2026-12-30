"""Out-of-time evaluation. Each origin gets its own outreach budget."""
import numpy as np
import pandas as pd
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
    log_loss, precision_recall_curve, roc_auc_score, auc)

from modeling import SEED

BUDGETS = (5, 10, 20)
EDGES = np.array([0, .01, .02, .04, .08, .16, .32, .64, 1])


def reliability(y, p):
    bins = np.searchsorted(EDGES[1:-1], p, side="right")
    return pd.DataFrame(dict(y=y, p=p)).groupby(bins).agg(
        n=("y", "size"), predicted=("p", "mean"), observed=("y", "mean"))


def selected(p, budget):
    """Sorted keys upstream. Shared random priority breaks ties without labels."""
    tie = np.random.default_rng(SEED).permutation(len(p))
    order = np.lexsort((tie, -np.asarray(p)))
    mask = np.zeros(len(p), bool)
    mask[order[:len(p)*budget//100]] = True
    return mask


def metrics(y, p, alert=False):
    precision, recall, _ = precision_recall_curve(y, p)
    tn, fp, fn, tp = confusion_matrix(y, p >= .5, labels=[0, 1]).ravel()
    result = dict(n=len(y), events=int(y.sum()), AP=average_precision_score(y, p),
                  PRarea=auc(recall, precision) if p.nunique() > 2 else np.nan, ROC=roc_auc_score(y, p),
                  TN=tn, FP=fp, FN=fn, TP=tp, precision=tp/max(1, tp+fp),
                  recall=tp/(tp+fn), F1=2*tp/(2*tp+fp+fn))
    if not alert:
        rel = reliability(y, p)
        result.update(Brier=brier_score_loss(y, p), loss=log_loss(y, p),
                      ECE=np.average(abs(rel.predicted-rel.observed), weights=rel.n))
    for k in BUDGETS:
        chosen = selected(p, k)
        result[f"R{k}"] = y[chosen].sum()/y.sum()
        result[f"P{k}"] = y[chosen].mean()
        result[f"lift{k}"] = result[f"P{k}"]/y.mean()
    return result


def table(scores):
    rows = []
    for t, g in scores.sort_index().groupby(level="cut"):
        for name, p in g.drop(columns="y").items():
            if p.isna().all() and name.endswith("*"):
                continue
            if not p.between(0, 1).all():
                raise ValueError("Missing or invalid score")
            rows.append(dict(cut=t, model=name, **metrics(g.y, p, name=="Alert")))
    return pd.DataFrame(rows).set_index(["model", "cut"]).sort_index()


def bootstrap(scores, names, draws=1000):
    """Paired cluster resampling conditional on fitted models and fixed contact lists."""
    homes = scores.index.get_level_values("h").unique()
    rng = np.random.default_rng(SEED)
    weights = rng.multinomial(len(homes), np.full(len(homes), 1/len(homes)), draws)
    results = {}
    for name in names:
        samples = []
        for _, g in scores.sort_index().groupby(level="cut"):
            p, y = g[name].to_numpy(), g.y.to_numpy()
            if np.isnan(p).any():
                raise ValueError("Use common dates for paired comparisons")
            w = weights[:, homes.get_indexer(g.index.get_level_values("h"))]
            order = np.argsort(-p)
            ends = np.r_[np.flatnonzero(np.diff(p[order])), len(y)-1]
            # Compute weighted precision at the end of each tied score group.
            hits = np.cumsum(w[:, order] * y[order], axis=1)[:, ends]
            mass = np.cumsum(w[:, order], axis=1)[:, ends]
            prec = hits / np.maximum(mass, 1)
            ap = (prec * np.diff(hits, prepend=0, axis=1)).sum(axis=1)/hits[:, -1]
            r10 = (w * (selected(p, 10)*y)).sum(axis=1)/hits[:, -1]
            brier = (w * (p-y)**2).sum(axis=1)/w.sum(axis=1)
            samples.append(np.array([ap, r10, brier]))
        results[name] = np.mean(samples, axis=0)
    rows = {}
    for name, values in results.items():
        lo, hi = np.quantile(values, [.025, .975], axis=1)
        diff = np.quantile(values[0]-results[names[0]][0], [.025, .975])
        rows[name] = [*lo, *hi, *diff]
    return pd.DataFrame.from_dict(rows, orient="index", columns=[
        "AP_low", "R10_low", "Brier_low", "AP_high", "R10_high", "Brier_high",
        "delta_AP_low", "delta_AP_high"])


def subgroups(x, scores, name):
    z = x.loc[scores.index]
    rows = []
    groups = {"sparse": z.sparse_gaps > 0, "timing": z.no_timing == 0,
              "campaign": z.campaigns_ever > 0, "redeemed112": z.redemptions_112 > 0}
    for key, mask in groups.items():
        for flag, g in scores.groupby(mask):
            rows.append(dict(group=key, present=flag, n=len(g), events=g.y.sum(),
                rate=g.y.mean(), predicted=g[name].mean(),
                AP=average_precision_score(g.y, g[name]) if g.y.nunique()==2 else np.nan,
                Brier=brier_score_loss(g.y, g[name])))
    return pd.DataFrame(rows).set_index(["group", "present"])
