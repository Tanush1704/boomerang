"""Development-only category lapse analysis. All category measures use distinct days."""
from pathlib import Path
import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss, log_loss
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

import churn
from evaluation import selected, reliability

KEY = ["cut", "h", "dept", "cat"]
PAIR = KEY[1:]
ORIGINS = churn.CUTS[1:]
ROOT = Path("data/phase7")


def connect():
    db = duckdb.connect(config={"threads": 2, "memory_limit": "2GB"})
    db.execute("""CREATE TABLE visits AS
        SELECT household_key h, department dept, commodity_desc cat, day d,
               sum(sales_value)::DOUBLE sales
        FROM 'data/processed/lines.parquet'
        WHERE day BETWEEN 1 AND 560 AND quantity>0 AND activity='grocery'
        GROUP BY ALL""")
    return db


def check(t):
    if type(t) is not int or t not in churn.CUTS or t+56 > churn.END:
        raise ValueError("Only complete development origins are allowed")


def history(db, t, *, final=False):
    if not (final and t in (560,616)):
        check(t)
    # Filter before lag. Grocery denominators include every qualifying category.
    db.execute(f"""CREATE OR REPLACE TEMP TABLE past AS
        SELECT *, {t}-d age, d-lag(d) OVER
        (PARTITION BY h,dept,cat ORDER BY d) gap FROM visits WHERE d BETWEEN 1 AND {t}""")
    a = db.execute(f"""WITH homes AS (
        SELECT h, min(age) grocery_recency, count(distinct d) FILTER(WHERE age<112) grocery_days,
        count(distinct d) FILTER(WHERE age<56) g_now,
        sum(sales) FILTER(WHERE age<56) g_sales,
        sum(sales) FILTER(WHERE age BETWEEN 56 AND 111) g_before
        FROM past GROUP BY h HAVING max(age)>=111 AND grocery_days>=4),
        pairs AS (
        SELECT h,dept,cat,min(age) recency, max(age)-min(age) span,
        max(age) tenure, count(gap) gaps, median(gap) typical,
        stddev_samp(gap)/avg(gap) cv, max(gap) longest,
        countif(age<112) days112, countif(age<56) recent,
        count(distinct age//28) FILTER(WHERE age<112) blocks,
        coalesce(sum(sales) FILTER(WHERE age<56),0) sales_now,
        coalesce(sum(sales) FILTER(WHERE age BETWEEN 56 AND 111),0) sales_before,
        stddev_samp(sales)/nullif(avg(sales),0) sales_cv,
        countif(age BETWEEN 308 AND 363) last_year
        FROM past WHERE dept IS NOT NULL AND cat IS NOT NULL
        GROUP BY h,dept,cat HAVING days112>=2)
        SELECT {t} AS cut,* FROM pairs JOIN homes USING(h) ORDER BY h,dept,cat""").df()
    a = a.set_index(KEY, verify_integrity=True).astype(float)
    a["prior"] = a.days112-a.recent
    a["g_prior"] = a.grocery_days-a.g_now
    a["relative"] = a.recency/a.typical
    a["loyalty"] = a.days112/a.grocery_days
    a["share_now"] = a.sales_now/a.g_sales.replace(0, np.nan)
    a["share_before"] = a.sales_before/a.g_before.replace(0, np.nan)
    a["share_change"] = a.share_now-a.share_before
    a["sales_change"] = a.sales_now-a.sales_before
    a["day_change"] = a.recent-a.prior
    a["g_change"] = a.g_now-a.g_prior
    a["last_year"] = a.last_year.where(a.tenure>=363)
    return a.round(8)


def outcomes(db, index, t, *, final=False):
    if not (final and t in (560,616)):
        check(t)
    if not (index.get_level_values("cut")==t).all():
        raise ValueError("Mismatched origin")
    future = db.execute("""SELECT DISTINCT h,dept,cat FROM visits
                           WHERE d>? AND d<=?""", [t,t+56]).df()
    active = index.get_level_values("h").isin(future.h)
    back = index.droplevel("cut").isin(pd.MultiIndex.from_frame(future))
    # Whole-household lapses are undefined for the conditional task.
    return pd.Series(np.where(active, (~back).astype(float), np.nan), index=index, name="partial")


def development(db):
    rows = [history(db,t) for t in churn.CUTS]
    x = pd.concat(rows, verify_integrity=True)
    y = pd.concat([outcomes(db,a.index,t) for a,t in zip(rows,churn.CUTS)])
    return x, y


def cohorts(x):
    return {"2 days": x.days112>=2, "3 days": x.days112>=3, "4 days": x.days112>=4,
            "6 days": x.days112>=6,
            "established": (x.days112>=3)&(x.gaps>=5)&(x.span>=56),
            "regular": (x.days112>=3)&(x.gaps>=5)&(x.span>=56)&(x.cv<=1)&(x.typical<=28)}


def coverage(x,y):
    rows = {}
    for name, keep in cohorts(x).items():
        z, target = x[keep], y[keep]
        alarm = z.recency>=28
        rows[name] = [len(z), z.index.get_level_values("h").nunique(),
                      z.index.droplevel(["dept","cat"]).nunique(), target.isna().sum(),
                      target.mean(), z.typical.median(), z.cv.median(), z.sales_cv.median(),
                      z.loyalty.median(), alarm.sum(), 1-target[alarm].mean()]
    return pd.DataFrame.from_dict(rows, orient="index", columns=[
        "pairs","homes","snapshots","whole","lapse","gap","cv","sales_cv","loyalty","alarms","back"])

MODELS = ["Logistic", "Forest"]
FIELDS = ["recency","relative","typical","cv","longest","days112","gaps","span",
          "blocks","sales_cv","recent","day_change","sales_now","sales_change",
          "share_now","share_change","loyalty","grocery_recency","grocery_days",
          "g_change","last_year"]


def rules(x):
    r = pd.DataFrame(index=x.index)
    r["Recency"] = x.recency / 28
    r["Relative"] = x.relative / 3
    r["Fixed28"] = x.recency>=28
    r["Fixed42"] = x.recency>=42
    r["Personal"] = x.recency>=np.ceil(3*x.typical).clip(28,90)
    r["Frequency"] = x.day_change<0
    r["Sales"] = x.sales_change<0
    r["Share"] = x.share_change<0
    # A price or mix change alone cannot raise the combined alert.
    r["Combined"] = (r.Fixed28 | r.Personal).astype(int) + r.Frequency.astype(int)*(
        1+r.Sales.astype(int)+r.Share.astype(int))
    return r.astype(float)


def split(x,y,t):
    if t not in ORIGINS or not x.index.equals(y.index):
        raise ValueError("Expected aligned development data")
    dates = x.index.get_level_values("cut")
    if not dates.isin(churn.CUTS).all():
        raise ValueError("Unexpected origin")
    train = (dates+56<=t) & y.notna().to_numpy()
    valid = dates==t
    return x.loc[train,FIELDS], y.loc[train], x.loc[valid,FIELDS]


def fit_fold(x,y,t):
    a,b,v = split(x,y,t)
    scores = rules(x.loc[v.index])
    # A prior-year proxy is unavailable throughout early training windows.
    a = a.dropna(axis=1, how="all")
    v = v[a.columns]
    for name, model in [
        ("Logistic", LogisticRegression(C=.1, max_iter=1000)),
        ("Forest", RandomForestClassifier(n_estimators=80, max_depth=12,
            min_samples_leaf=40, random_state=42, n_jobs=2))]:
        pipe = make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                             StandardScaler(), model)
        pipe.fit(a,b)
        # Sum tree probabilities in a fixed order even when training in parallel.
        if name == "Forest":
            model.set_params(n_jobs=1)
        scores[name] = pipe.predict_proba(v)[:,1]
    return scores


@threadpool_limits.wrap(limits=1)
def experiment(x,y):
    keep = cohorts(x)["established"]
    return pd.concat([fit_fold(x[keep],y[keep],t) for t in ORIGINS],
                     verify_integrity=True)


def evaluate(scores, y):
    """Rank all candidates first. Use the future-active subset only for diagnostics."""
    rows = []
    for t,g in scores.sort_index().groupby(level="cut"):
        target = y.loc[g.index]
        observed = target.dropna()
        for name, p in g.items():
            q = p.loc[observed.index]
            flagged = q >= {"Combined":2,"Recency":1,"Relative":1}.get(name,.5)
            row = dict(cut=t, method=name, candidates=len(p), active=len(q),
                       cases=int(observed.sum()), AP=average_precision_score(observed,q),
                       ROC=roc_auc_score(observed,q), flags=int(flagged.sum()),
                       precision=observed[flagged].mean(), recall=observed[flagged].sum()/observed.sum())
            if name in MODELS:
                rel = reliability(observed,q)
                row.update(Brier=brier_score_loss(observed,q), loss=log_loss(observed,q),
                           ECE=np.average(abs(rel.predicted-rel.observed),weights=rel.n))
            for k in (5,10,20):
                picked = target[selected(p,k)]
                row.update({f"slots{k}":len(picked), f"hits{k}":int(picked.sum()),
                            f"whole{k}":int(picked.isna().sum()),
                            f"P{k}":picked.sum()/len(picked), f"R{k}":picked.sum()/observed.sum()})
            rows.append(row)
    return pd.DataFrame(rows).set_index(["method","cut"])


def queue(scores, name="Logistic", budget=10):
    return scores[name].groupby(level="cut").transform(lambda p: selected(p,budget))


def intervals(scores, y, draws=1000):
    """Cluster bootstrap of fixed queue precision and recall, pooled over origins."""
    homes = scores.index.get_level_values("h").unique()
    rng = np.random.default_rng(42)
    w = rng.multinomial(len(homes),np.full(len(homes),1/len(homes)),draws)
    def sum_by_home(values):
        return w @ values.groupby(level="h").sum().reindex(homes).to_numpy(dtype=float)
    events = y.loc[scores.index].eq(1)
    total = sum_by_home(events)
    rows = {}
    for name in scores:
        chosen = queue(scores,name)
        hits = sum_by_home(chosen & events)
        rows[name] = hits/sum_by_home(chosen), hits/total
    return pd.DataFrame.from_dict({name:np.quantile(
        [p,r,r-rows["Logistic"][1]], [.025,.975], axis=1).T.flatten()
        for name,(p,r) in rows.items()},orient="index",columns=[
        "P_low","P_high","R_low","R_high","vs_log_low","vs_log_high"])


def diagnostics(x,y,scores):
    z = x.loc[scores.index]
    z = z.assign(target=y.loc[z.index], picked=queue(scores))
    flags = {"Supported":eligible_signal(z), "Prior-year absence":z.last_year.eq(0),
             "Irregular":z.cv>1, "Slow":z.typical>28, "Grocery decline":z.g_change<0,
             "One year available":z.last_year.notna(),
             "Sales fall, days stable":(z.sales_change<0)&(z.day_change==0),
             "Few grocery days":z.g_now<2}
    rows = []
    for key, flag in flags.items():
        for present, a in z.groupby(flag):
            q = a[a.picked]
            rows.append([key,present,len(a),a.target.mean(),len(q),q.target.eq(1).mean(),
                         q.target.eq(0).mean(),q.target.isna().mean()])
    return pd.DataFrame(rows, columns=["group","present","n","lapse","picked","partial",
                                       "returned","whole"]).set_index(["group","present"])


def grocery():
    """Frozen Phase 6 out-of-time probabilities. Read no contemporary outcomes."""
    p = pd.read_csv("data/phase6/development.csv", usecols=["cut","h","Forest"])
    p = p.set_index(KEY[:2], verify_integrity=True).sort_index().Forest
    if len(p)!=9581 or set(p.index.get_level_values("cut"))!=set(ORIGINS):
        raise ValueError("Run notebook 06 to restore development predictions")
    return p


def eligible_signal(z):
    return ((z.cv<=1)&(z.typical<=28)&(z.g_now>=2)&
            ~z.last_year.eq(0))


def states(x,scores,risk,method):
    """Mutually exclusive household triage. Sustained refers to observed historical absence."""
    z = x.loc[scores.index]
    ok = eligible_signal(z)
    flag = queue(scores,method)&ok
    repeated = flag & z.recency.ge(56) & z.relative.ge(3)
    frame = pd.DataFrame(dict(ok=ok, flag=flag, sustained=repeated))
    counts = frame.groupby(level=["cut","h"]).sum().reindex(risk.index,fill_value=0)
    high = risk.groupby(level="cut").transform(lambda p: selected(p,10))
    counts["state"] = np.select([high, counts.ok.eq(0), counts.flag.ge(2),
                                 counts.sustained.gt(0), counts.flag.eq(1)],
        ["Overall risk","Insufficient","Multiple","Sustained","Potential"], default="Stable")
    return counts


def later(x,y,scores,method):
    """For origins through 448, observe another complete window after confirmation."""
    z = x.loc[scores.index]
    hits = queue(scores,method)&eligible_signal(z)
    observed = y.loc[z.index]
    recent = pd.DataFrame(dict(flagged=hits,
                               confirmed=observed.eq(1)&hits))
    recent = recent[observed.notna() & (z.index.get_level_values("cut")<=448)]
    by_home = recent.groupby(level=KEY[:2]).any()
    following = duckdb.read_parquet(
        "data/features/y.parquet").df()
    following["cut"] -= 56
    result = by_home.join(following.set_index(KEY[:2]).nonreturn56)
    return result.groupby(["flagged","confirmed"]).nonreturn56.agg(
        ["size","count","sum","mean"])


def examples(x,y,scores,triage,method):
    z = x.loc[scores.index].copy()
    z["score"] = scores[method]
    z["supported"] = eligible_signal(z)
    z["picked"] = queue(scores,method)&z.supported
    z["state"] = triage.state.reindex(z.index.droplevel(["dept","cat"])).to_numpy()
    z["priority"] = z.score.where(z.state!="Stable",-z.score)
    z = z.reset_index().sort_values(["state","picked","supported","priority","cut","h","dept","cat"],
                                    ascending=[True,False,False,False,True,True,True,True])
    # Choose by historical score and support before attaching follow-up.
    z = z.drop_duplicates("state").set_index(KEY)
    outcome = y.loc[z.index]
    z["follow_up"] = np.select([outcome.isna(),outcome.eq(1)],
        ["Whole lapse","Category lapse"], default="Category return")
    return z.reset_index().set_index("state")[["cut","dept","cat","prior","recent","recency",
        "typical","cv","g_now","score","follow_up"]]


def plot(results, scores, y):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1,3,figsize=(14,4),layout="constrained")
    for name,color in zip(["Fixed28","Recency","Combined","Forest","Logistic"],
                          ["#64748b","#d97706","#7c3aed","#0284c7","#065f46"]):
        a = results.loc[name]
        axes[0].plot(a.index,a.AP,"o-",label=name,color=color)
        axes[1].plot([5,10,20],a[["R5","R10","R20"]].mean(),"o-",color=color)
        if name in MODELS:
            obs = y.loc[scores.index].dropna()
            rel = reliability(obs,scores.loc[obs.index,name])
            axes[2].plot(rel.predicted,rel.observed,"o-",color=color,label=name)
    axes[2].plot([0,.8],[0,.8],"--",color="gray")
    axes[0].set(xticks=ORIGINS,ylim=(0,.42))
    axes[0].legend(fontsize=8,ncol=2,loc="lower left")
    axes[1].set_xticks([5,10,20])
    axes[2].legend()
    for ax,title,xlabel,ylabel in zip(axes,["Continued shoppers","All review slots","Conditional reliability"],
            ["Study day","Capacity (%)","Predicted fraction"],["Average precision","Mean recall","Observed fraction"]):
        ax.set(title=title,xlabel=xlabel,ylabel=ylabel)
        ax.grid(alpha=.2)
    return fig


def resumption(db, scores, y):
    """Second-window return after an observed partial lapse, without re-eligibility."""
    selected_pairs = queue(scores)
    rows = []
    for t in ORIGINS[:-1]:
        idx = scores.index[(scores.index.get_level_values("cut")==t) &
                           y.loc[scores.index].eq(1).to_numpy()]
        later_idx = pd.MultiIndex.from_arrays(
            [np.full(len(idx), t+56), *(idx.get_level_values(k) for k in PAIR)], names=KEY)
        status = outcomes(db,later_idx,t+56)
        rows.append(pd.DataFrame({"selected":selected_pairs.loc[idx].to_numpy(),
                                  "return":status.eq(0).to_numpy(),
                                  "whole":status.isna().to_numpy()}))
    return pd.concat(rows).groupby("selected").agg(
        pairs=("return","size"), back=("return","sum"), rate=("return","mean"),
        whole=("whole","sum"))
