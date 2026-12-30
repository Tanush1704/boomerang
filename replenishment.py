"""Phase 8. Development-only repeat purchases at product and category grain."""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from churn import CUTS, END
from evaluation import reliability, selected

ROOT = Path("data/phase8")
WINDOWS = (7, 14, 28)
GRAINS = ("product", "category")
KEY = ["cut", "h", "dept", "cat", "item"]
CYCLES = ["population", "mean_gap", "median_gap", "weighted", "robust"]


def check(t, level):
    if type(t) is not int or t not in CUTS or t + max(WINDOWS) > END or level not in GRAINS:
        raise ValueError("Expected a complete development origin and known grain")


def connect():
    db = duckdb.connect(config={"threads": 2, "memory_limit": "3GB"})
    db.execute("""CREATE TABLE product AS SELECT household_key h, department dept,
        commodity_desc cat, product_id item, day d, sum(quantity)::DOUBLE units
        FROM 'data/processed/lines.parquet'
        WHERE day BETWEEN 1 AND 560 AND quantity>0 AND activity='grocery'
        GROUP BY ALL""")
    db.execute("""CREATE TABLE category AS SELECT h,dept,cat,0 item,d,
        count(*)::DOUBLE units FROM product GROUP BY ALL""")
    return db


def history(db, t, level, *, final=False):
    """Condition on a recent purchase, not on subsequent observation of a return."""
    if not (final and t in (560,616) and level in GRAINS):
        check(t, level)
    db.execute(f"""CREATE OR REPLACE TEMP TABLE hist AS
        SELECT *, {t}-d age, d-lag(d) OVER w AS gap,
            row_number() OVER (PARTITION BY h,dept,cat,item ORDER BY d DESC) AS rn
        FROM {level} WHERE d BETWEEN 1 AND {t}
        WINDOW w AS (PARTITION BY h,dept,cat,item ORDER BY d)""")
    return db.execute(f"""WITH homes AS (
        SELECT h,count(distinct d) FILTER(WHERE age<112) grocery,
            min(age) g_age FROM hist GROUP BY h HAVING max(age)>=111 AND grocery>=4),
        pop AS (SELECT dept,cat,item,median(gap) population,count(distinct h) popularity
            FROM hist GROUP BY ALL),
        pairs AS (
            SELECT h,dept,cat,item,min(age) elapsed, max(age)-min(age) span,
                countif(age<112) freq,count(gap) gaps,avg(gap) mean_gap,
                median(gap) median_gap,stddev_samp(gap)/avg(gap) cv,
                weighted_avg(gap,pow(.75,rn-1)) weighted,
                quantile_cont(gap,.25) q1,quantile_cont(gap,.75) q3,
                avg(gap) FILTER(WHERE rn<=3) recent_gap,
                avg(gap) FILTER(WHERE rn>3) early_gap,
                max(units) FILTER(WHERE rn=1)/
                    nullif(median(units) FILTER(WHERE rn>1),0) quantity_ratio,
                CASE WHEN max(age)>=363 THEN countif(age BETWEEN 336 AND 363) END annual
            FROM hist WHERE dept IS NOT NULL AND cat IS NOT NULL
            GROUP BY h,dept,cat,item HAVING min(age)<112)
        SELECT {t} AS cut,*, (q1+2*median_gap+q3)/4 robust,
            recent_gap/nullif(early_gap,0) pace
        FROM pairs JOIN homes USING(h) JOIN pop USING(dept,cat,item)
        ORDER BY h,dept,cat,item""").df().round(8)


def follow_up(db, x, t, level, *, final=False):
    """Wait until first future purchase, or missing if unresolved by day t+28."""
    if not (final and t in (560,616) and level in GRAINS):
        check(t, level)
    if not x.cut.eq(t).all():
        raise ValueError("Cutoff mismatch")
    future = db.execute(f"""SELECT h,dept,cat,item,min(d)-? AS wait_days FROM {level}
        WHERE d>? AND d<=? GROUP BY ALL""", [t,t,t+28]).df()
    return x[KEY].merge(future, how="left", on=KEY[1:], validate="1:1").wait_days.astype(float)


def build(db, level):
    blocks = []
    for t in CUTS:
        x = history(db, t, level)
        x["wait_days"] = follow_up(db, x, t, level)
        blocks.append(x)
    return pd.concat(blocks, ignore_index=True)


def inputs(x):
    """No keys or future information. Missing cycles have explicit support indicators."""
    fields = ["elapsed","freq","gaps","span","grocery","g_age","popularity",
              "population","median_gap","mean_gap","weighted","cv","pace",
              "quantity_ratio","annual"]
    z = x[fields].copy()
    z["relative"] = x.elapsed/x.median_gap
    z["share"] = x.freq/x.grocery
    return np.log1p(z.fillna(-.5)).to_numpy()


def forecast(data, t, window):
    check(t,"product")
    if t==CUTS[0] or window not in WINDOWS or not data.cut.isin(CUTS).all():
        raise ValueError("Invalid fold")
    train = data.loc[data.cut+window<=t]
    x = data.loc[data.cut==t]
    y = train.wait_days.le(window).astype(int)
    # Earlier anchors include unresolved observations as no event in this window.
    def rate(keys, strength):
        agg = y.groupby([train[k] for k in keys]).agg(["sum","size"])
        probs = (agg["sum"]+strength*y.mean())/(agg["size"]+strength)
        return x[keys].join(probs.rename("rate"), on=keys).rate.fillna(y.mean())
    result = pd.DataFrame(index=x.index)
    result["empirical"] = rate(["freq_band","age_band"],20)
    result["pooled"] = rate(["dept","cat","freq_band"],50)
    model = make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=300))
    model.fit(inputs(train), y)
    result["logistic"] = model.predict_proba(inputs(x))[:,1]
    return result


@threadpool_limits.wrap(limits=1)
def predict(data):
    data = data.copy()
    data["freq_band"] = np.digitize(data.freq,[2,3,5,8,12])
    data["age_band"] = np.digitize(data.elapsed,[7,14,28,56,84])
    for w in WINDOWS:
        pred = pd.concat([forecast(data,t,w) for t in CUTS[1:]])
        data = data.join(pred.add_suffix(str(w)))
    return data[data.cut!=CUTS[0]].reset_index(drop=True)


def due(a, method):
    # A missed due date moves to tomorrow, never to a negative wait.
    return (a[method]-a.elapsed).clip(lower=1)


def timing(a):
    b = a[a.gaps>=3]
    rows = []
    for method in CYCLES:
        wait = due(b,method)
        errors = (wait-b.wait_days).abs()
        for w in WINDOWS:
            alert = wait.le(w)
            event = b.wait_days.le(w)
            rows.append([method,w,len(b),errors.count(),errors.mean(),errors.median(),
                         alert.sum(),event[alert].mean(),alert[event].mean()])
    return pd.DataFrame(rows,columns=["method","days","pairs","observed","MAE","MedAE",
                                      "alerts","precision","recall"])


def support(a):
    rows = []
    for n in (3,5,8):
        for limit in (np.inf,1,.5):
            z = a[(a.gaps>=n)&(a.cv<=limit)]
            error = (due(z,"median_gap")-z.wait_days).abs()
            event = z.wait_days.le(14)
            rows.append([n,limit,len(z),len(z)/len(a),z.groupby(["cut","h"]).ngroups,
                         error.count(),error.mean(),error.median(),event.mean(),
                         event[z.logistic14>=.5].mean(),brier_score_loss(event,z.logistic14)])
    return pd.DataFrame(rows,columns=["min_gaps","max_cv","pairs","coverage","homes_at_cut",
        "observed","MAE","MedAE","rate14","precision50","Brier"])


def bands(a):
    masks = {"one visit":a.gaps.eq(0),"1–2 gaps":a.gaps.between(1,2),
             "regular":(a.gaps>=3)&(a.cv<=1),"irregular":(a.gaps>=3)&(a.cv>1),
             "frequent":(a.gaps>=3)&(a.median_gap<=14),
             "slow":(a.gaps>=3)&(a.median_gap>28),
             "slowing":a.pace>1.5,"faster":a.pace<2/3,
             "large last":(a.gaps>=3)&(a.quantity_ratio>=2),
             "ordinary last":(a.gaps>=3)&(a.quantity_ratio<2),
             "annual repeat":a.annual>0,"annual quiet":a.annual==0,
             "short span":(a.gaps>=3)&(a.span<56),
             "long span":(a.gaps>=3)&(a.span>=56)}
    rows = []
    for label,mask in masks.items():
        z = a[mask]
        y = z.wait_days.le(14)
        rows.append([label,len(z),z.freq.median(),z.span.median(),z.mean_gap.dropna().median(),
                     z.median_gap.dropna().median(),z.cv.dropna().median(),y.mean(),z.logistic14.mean(),
                     ((z.logistic14-y)**2).mean(),(due(z,"median_gap")-z.wait_days).abs().mean()])
    return pd.DataFrame(rows,columns=["group","pairs","freq","span","mean_gap","median_gap",
                                      "cv","rate14","forecast","Brier","MAE"])


def ranks(x, values):
    """One ranked list per decision, using a shared seeded tie priority."""
    tie = np.random.default_rng(42).permutation(len(x))
    order = np.lexsort((tie,-np.asarray(values),x.h.to_numpy(),x.cut.to_numpy()))
    g = x.iloc[order]
    starts = g.h.ne(g.h.shift()) | g.cut.ne(g.cut.shift())
    n = np.arange(len(x))
    r = np.empty(len(x),dtype=int)
    r[order] = 1+n-np.maximum.accumulate(np.where(starts,n,0))
    return r


def evaluation(a):
    """Common pool including singletons. No shopping-in-the-future restriction."""
    rows = []
    for t,g in a.groupby("cut"):
        baselines = {"popular":g.popularity,"recent":-g.elapsed,"repeat":g.freq}
        for w in WINDOWS:
            y = g.wait_days.le(w)
            for name,p in {**baselines,**{k:g[k+str(w)] for k in
                           ("empirical","pooled","logistic")}}.items():
                r = ranks(g,p)
                row = dict(cut=t,days=w,method=name,n=len(g),events=int(y.sum()),
                           AP=average_precision_score(y,p))
                for k in (1,3):
                    picks = r<=k
                    row.update({f"slots{k}":picks.sum(), f"hits{k}":y[picks].sum(),
                                f"P{k}":y[picks].mean(),f"R{k}":picks[y].mean()})
                if name not in baselines:
                    rel = reliability(y,p)
                    flag = p>=.5
                    row.update(Brier=brier_score_loss(y,p),loss=log_loss(y,p),
                               ECE=np.average(abs(rel.predicted-rel.observed),weights=rel.n),
                               precision=y[flag].mean(),recall=flag[y].mean())
                rows.append(row)
    return pd.DataFrame(rows)


def uncertainty(a, draws=1000):
    """Resample households, retaining their entire out-of-time history."""
    by_home = {}
    for name,p in [("logistic",a.logistic14),("repeat",a.freq),("empirical",a.empirical14),
                   ("pooled",a.pooled14),("recent",-a.elapsed)]:
        z = a.loc[ranks(a,p)==1]
        by_home[name] = z.wait_days.le(14).groupby(z.h).sum()
    hits = pd.DataFrame(by_home)
    counts = a.groupby("h").cut.nunique().reindex(hits.index)
    weights = np.random.default_rng(42).multinomial(len(hits),np.full(len(hits),1/len(hits)),draws)
    p = weights @ hits.values / (weights @ counts.values)[:,None]
    return pd.DataFrame(np.c_[np.quantile(p,[.025,.975],axis=0).T,
        np.quantile(p-p[:,[0]],[.025,.975],axis=0).T],index=hits.columns,
        columns=["low","high","diff_low","diff_high"]).rename_axis("method").reset_index()

HOME = ["cut","h"]
GROUP = HOME+["dept","cat"]


def hierarchy(product, category, minimum=5, floor=.2):
    """One illustrative forecast per household-date. Preserve the event grain."""
    base = category[HOME].drop_duplicates()
    offers = []
    for a,mask,field,label in [
        (product,product.gaps>=minimum,"logistic14","Product"),
        (category,category.gaps>=minimum,"logistic14","Category"),
        (category,category.popularity>=100,"pooled14","Broad")]:
        z = a.loc[mask & a[field].ge(floor)].copy()
        z["prob"] = z[field]
        z["level"] = label
        offers.append(z.sort_values("prob",ascending=False,kind="stable").drop_duplicates(HOME))
    picks = pd.concat(offers).drop_duplicates(HOME)
    result = base.merge(picks,how="left",on=HOME,validate="1:1")
    result["level"] = result.level.fillna("Abstain")
    result.loc[result.level!="Product","item"] = np.nan
    return result


def fallback(product,category):
    rows = []
    for n in (3,5,8):
        z = hierarchy(product,category,n)
        for label,g in z.groupby("level"):
            rows.append([n,label,len(g),len(g)/len(z),g.prob.mean(),
                         g.wait_days.le(14).mean() if label!="Abstain" else np.nan])
    return pd.DataFrame(rows,columns=["minimum","level","count","coverage","estimate","hit14"])


def integration(z):
    """Read only locked-in development predictions, never their labels."""
    risk = pd.read_csv("data/phase6/development.csv",usecols=HOME+["Forest"])
    part = pd.read_csv("data/phase7/scores.csv",usecols=GROUP+["Logistic"])
    for a,name in [(risk,"Forest"),(part,"Logistic")]:
        a["high_"+name] = a.groupby("cut")[name].transform(lambda p:selected(p,10))
    g = z.merge(risk,on=HOME,validate="1:1").merge(part,on=GROUP,how="left",validate="m:1")
    if len(g)!=len(z):
        raise ValueError("Missing household forecasts")
    g["state"] = np.select([g.high_Forest,g.high_Logistic.eq(True),
        g.level.isin(["Abstain","Broad"]),g.cv.gt(1),g.elapsed.gt(g.median_gap),
        (g.median_gap-g.elapsed).le(14)],
        ["Overall risk","Category risk","Insufficient","Irregular","Overdue","Upcoming"],
        default="Later")
    g["hit"] = g.wait_days.le(14).astype(float).where(g.level!="Abstain")
    return g


def interactions(g):
    return g.groupby(["state","level"]).agg(n=("h","size"),risk=("Forest","mean"),
        matched=("Logistic","count"),conditional=("Logistic","mean"),
        forecast=("prob","mean"),observed=("hit","mean")).reset_index()


def cases(g):
    # Explicitly retrospective illustration of a recovery. Others selected by score.
    rows = []
    for label,mask in [
        ("Routine",g.level.eq("Product")&g.state.eq("Upcoming")),
        ("Fallback",g.level.eq("Category")&g.state.eq("Upcoming")),
        ("Recovery",g.state.eq("Overdue")&g.hit.eq(1)),
        ("Irregular",g.state.eq("Irregular")),
        ("Disengagement",g.state.eq("Category risk")),
        ("Overall",g.state.eq("Overall risk"))]:
        pool = g[mask].sort_values("prob")
        a = pool.iloc[len(pool)//2]
        rows.append([label,a.cut,a.level,a["cat"],a.gaps,a.elapsed,a.median_gap,a.cv,
                     a.prob,a.Forest,a.Logistic,a.wait_days])
    return pd.DataFrame(rows,columns=["example","cut","level","category","gaps","age",
        "median","cv","estimate","overall","conditional","wait"])


def alternatives(p,c):
    """Different SKU first, including same-day ties in favour of the focal SKU."""
    a = p.loc[p.gaps>=3].merge(c[GROUP+["wait_days"]],on=GROUP,how="left",
                              suffixes=("","_cat"),validate="m:1")
    back = a.wait_days_cat.notna()
    other = back & (a.wait_days_cat<a.wait_days.fillna(29))
    return pd.DataFrame({"supported":[len(a)],"category_back":[back.sum()],
        "other_first":[other.sum()],"category_only":[(back&a.wait_days.isna()).sum()]})


def adaptive(c):
    """Historical category cadence chooses one of three independently scored horizons."""
    horizon = np.select([c.population<=7,c.population<=14],[7,14],default=28)
    rows = []
    for w in WINDOWS:
        z = c[horizon==w]
        event = z.wait_days.le(w)
        p = z[f"logistic{w}"]
        rows.append([w,len(z),event.mean(),p.mean(),((event-p)**2).mean(),
                     z.wait_days.le(14).mean()])
    return pd.DataFrame(rows,columns=["days","pairs","event","estimate","Brier","fixed14"])


def window_timing(a):
    """Approximate mean return day conditional on return by day 28, never inventory."""
    b = a[a.gaps>=3]
    # Enforce nondecreasing cumulative probabilities only for this interpolation.
    p7,p14,p28 = np.maximum.accumulate(b[["logistic7","logistic14","logistic28"]].values,axis=1).T
    estimate = (4*p7+11*(p14-p7)+21.5*(p28-p14))/p28
    rows = []
    for name,days in [("constant14",14),("window_mean",estimate),
                      ("median_capped",due(b,"median_gap").clip(upper=28))]:
        error = (b.wait_days-days).abs()
        rows.append([name,error.count(),error.mean(),error.median()])
    return pd.DataFrame(rows,columns=["method","observed","MAE","MedAE"])


def broad_check(z,c):
    """Compare only on the same residual households with broad evidence available."""
    q = c[c.popularity>=100].merge(z.loc[z.level=="Broad",HOME],on=HOME)
    rows = []
    for field in ("pooled14","freq","logistic14"):
        first = q[ranks(q,q[field])==1]
        rows.append([field,len(first),first.wait_days.le(14).mean()])
    return pd.DataFrame(rows,columns=["method","slots","hit14"])


def plot(results):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    for row,level in enumerate(GRAINS):
        ax,bx = axes[row]
        d = results[level+"evaluation"].groupby(["method","days"]).P1.mean()
        for method,color in zip(["logistic","repeat","popular","recent","empirical"],
                                ["#075985","#d97706","#9333ea","#64748b","#059669"]):
            ax.plot(WINDOWS,d.loc[method],"o-",label=method,color=color)
        ax.set(title=level.title()+" · first choice",xticks=WINDOWS,
               xlabel="Forecast horizon (days)",ylabel="Mean hit rate")
        if not row:
            ax.legend(fontsize=8,ncol=2)
        b = results[level+"support"]
        for limit,label,color in [(np.inf,"All","#075985"),(1,"CV ≤ 1","#d97706"),(.5,"CV ≤ 0.5","#059669")]:
            part = b[b.max_cv==limit]
            bx.plot(part.coverage*100,part.MAE,"o-",label=label,color=color)
            for r in part.itertuples():
                bx.annotate(str(r.min_gaps),(r.coverage*100,r.MAE),xytext=(4,3),
                            textcoords="offset points",fontsize=8)
        bx.set(title=level.title()+" · minimum completed gaps",
               xlabel="Covered candidate pairs (%)",ylabel="Median-cycle MAE (days)")
        bx.margins(.14)
        bx.legend(fontsize=8,loc="lower right")
        for axis in (ax,bx):
            axis.grid(alpha=.18)
    return fig
