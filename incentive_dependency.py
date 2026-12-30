"""Observed adjustment patterns and recovery. Development days only."""
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from churn import CUTS
from evaluation import reliability
from replenishment import hierarchy, integration
import replenishment as rp

ROOT = Path("data/phase9")
END = 560
WINDOWS = (28, 56, 84)
FOLDS = ((280, 335), (336, 391), (392, 447), (448, 504))


def connect(*, through=560):
    if through not in (560,616,655,672,711):
        raise ValueError("Unknown observation boundary")
    db = duckdb.connect(config={"threads": 2, "memory_limit": "2GB"})
    db.execute(f"""CREATE TABLE l AS SELECT household_key h, day d, basket_id,
        department dept, commodity_desc cat, product_id, store_id, week_no,
        sales_value sales, has_retail retail, has_coupon coupon, has_match matched,
        has_retail OR has_coupon OR has_match adj, positive_retail,
        retail_disc,coupon_disc,coupon_match_disc
        FROM 'data/processed/lines.parquet' WHERE day BETWEEN 1 AND {through}
        AND quantity>0 AND activity='grocery'""")
    db.execute("""CREATE TABLE visits AS SELECT h,d,count(*) n,sum(sales) sales,
        sum(adj) a,sum(coupon) coupons,sum(retail) retailers,sum(matched) matches,
        count(distinct (dept,cat)) variety,
        d-lag(d) OVER(PARTITION BY h ORDER BY d) gap
        FROM l GROUP BY h,d""")
    db.execute(f"""CREATE TABLE red AS SELECT household_key h,day d,campaign,
        eligible_count,discounted_count,any_coupon
        FROM 'data/processed/redemptions.parquet' WHERE day BETWEEN 1 AND {through}""")
    db.execute(f"""CREATE TABLE assigned AS SELECT household_key h,a.campaign AS campaign,
        c.description kind,start_day s,end_day e,end_day-start_day+1 duration,
        coalesce(uses,0) uses
        FROM 'data/processed/assignments.parquet' a
        JOIN 'data/processed/campaigns.parquet' c USING(campaign)
        LEFT JOIN (SELECT h,campaign,count(*) uses FROM red GROUP BY ALL) r
        ON r.h=a.household_key AND r.campaign=a.campaign
        WHERE start_day>=1 AND end_day BETWEEN start_day AND {through}""")
    return db


def audit(db):
    queries = {
        "lines": """SELECT retail,coupon,matched,count(*) n,count(distinct h) homes,
            sum(sales) sales,avg(sales) per_line,sum(positive_retail) positive_retail,
            sum(retail_disc) retail_amt,sum(coupon_disc) coupon_amt,
            sum(coupon_match_disc) match_amt FROM l GROUP BY ALL ORDER BY ALL""",
        "redemptions": """SELECT eligible_count>0 eligible, discounted_count>0 linked_adjustment,
            count(*) events,count(distinct h) homes, sum(any_coupon) any_coupon_day
            FROM red GROUP BY ALL ORDER BY ALL""",
        "campaigns": """SELECT kind,count(distinct campaign) campaigns,count(*) assignments,
            count(distinct h) homes,min(duration) shortest,max(duration) longest,
            sum(uses) events,countif(uses>0) redeemed_assignments FROM assigned GROUP BY ALL ORDER BY kind""",
        "evidence": """SELECT (SELECT count(*) FROM red) redemptions,
            (SELECT count(*) FROM red ANTI JOIN assigned USING(h,campaign)) outside_completed,
            (SELECT count(*) FROM red ANTI JOIN visits USING(h,d)) without_grocery,
            (SELECT count(*) FROM visits WHERE coupons>0 AND NOT EXISTS
            (SELECT 1 FROM red WHERE red.h=visits.h AND red.d=visits.d)) coupon_days_no_redemption""",
        "promotions": """WITH p AS (SELECT week_no,store_id,product_id,pairs FROM
            'data/processed/promotions.parquet' WHERE week_no BETWEEN 1 AND 79)
            SELECT CASE WHEN pairs IS NULL THEN 'unmatched'
            WHEN regexp_matches(pairs,'[1-9A-Za-z]') THEN 'nonzero code'
            ELSE 'zero codes' END evidence,count(*) n,avg(adj::INT) adjusted
            FROM l LEFT JOIN p USING(week_no,store_id,product_id)
            WHERE week_no BETWEEN 1 AND 79 AND d<=546 GROUP BY ALL ORDER BY evidence"""
    }
    return {k:db.execute(q).df() for k,q in queries.items()}


def episodes(db):
    """Entry at the actual visit following 28 complete absent days."""
    return db.execute("""SELECT h,d t,gap silence,a/n anchor_share,n anchor_lines,
        coupons>0 anchor_coupon,
        row_number() OVER(PARTITION BY h ORDER BY d) episode
        FROM visits WHERE gap>=29 AND d>=113 ORDER BY d,h""").df()


def history(db, anchors, *, final=False):
    """Prior 112 days excluding anchor. No post-anchor data or assignment outcomes."""
    if not anchors.t.between(113,655 if final else END).all():
        raise ValueError("Outside development")
    keys = anchors[["h","t"]].drop_duplicates()
    hist = db.execute("""WITH past AS (
        SELECT k.h,t,count(*) FILTER(WHERE d>=t-112) freq,
        countif(d>=t-56) recent,countif(d BETWEEN t-112 AND t-57) prior,
        t-max(d) recency,count(gap) gaps,median(gap) typical,
        countif(d>=t-112 AND a<n) plain_days,
        countif(d>=t-112 AND a=n) fully_days,
        countif(d>=t-56 AND a<n)-countif(d BETWEEN t-112 AND t-57 AND a<n) plain_change,
        countif(d>=t-112 AND a>0) adjusted_days,
        countif(gap>=29) past_lapses,
        sum(n) FILTER(WHERE d>=t-112) line_count,
        sum(sales) FILTER(WHERE d>=t-112) value112,
        avg(variety) FILTER(WHERE d>=t-112) variety,
        sum(a) FILTER(WHERE d>=t-112)/sum(n) FILTER(WHERE d>=t-112) share,
        sum(coupons) FILTER(WHERE d>=t-112)/sum(n) FILTER(WHERE d>=t-112) coupon_share,
        sum(retailers) FILTER(WHERE d>=t-112)/sum(n) FILTER(WHERE d>=t-112) retail_share,
        sum(a) FILTER(WHERE d>=t-56)/sum(n) FILTER(WHERE d>=t-56) -
        sum(a) FILTER(WHERE d BETWEEN t-112 AND t-57)/sum(n)
          FILTER(WHERE d BETWEEN t-112 AND t-57) shift_share
        FROM keys k JOIN visits v ON k.h=v.h AND v.d<k.t GROUP BY k.h,t)
        SELECT past.*,
        (SELECT count(*) FROM red WHERE red.h=past.h AND d BETWEEN t-112 AND t-1) redemptions,
        (SELECT count(*) FROM assigned WHERE assigned.h=past.h AND e BETWEEN t-112 AND t-1) campaigns
        FROM past""").df()
    return anchors.merge(hist,on=["h","t"],how="left",validate="m:1")


def outcomes(db, anchors, w, *, final=False):
    """Retain incomplete windows as unknown even when early returns are visible."""
    end = 711 if final else END
    if w not in WINDOWS or not anchors.t.between(1,end).all():
        raise ValueError("Invalid recovery window")
    keys = anchors.loc[anchors.t+w<=end,["h","t"]].drop_duplicates()
    # Each anchor is itself day zero. Campaign end need not be a shopping day.
    follow = db.execute(f"""WITH obs AS (
        SELECT k.h,t,d,n,a,sales,d-coalesce(lag(d) OVER(PARTITION BY k.h,t ORDER BY d),t)-1 quiet
        FROM keys k JOIN visits v ON k.h=v.h AND d>t AND d<=t+{w})
        SELECT h,t,count(*) AS days,countif(d<=t+{w//2}) AS early,
        countif(d>t+{w//2}) AS late,countif(a>0) adjusted,
        countif(a<n) AS plain,countif(a=0) entirely_plain,
        sum(a)/sum(n) future_share,sum(sales) future_sales,
        greatest(max(quiet),t+{w}-max(d)) max_quiet
        FROM obs GROUP BY h,t""").df()
    result = keys.merge(follow,on=["h","t"],how="left")
    for k in ["days","early","late","adjusted","plain","entirely_plain","future_sales"]:
        result[k] = result[k].fillna(0)
    result["max_quiet"] = result.max_quiet.fillna(w)
    result["sustained"] = ((result.early>0)&(result.late>0)).astype(float)
    result["relapse"] = result.max_quiet.ge(28).astype(float)
    return anchors.merge(result,on=["h","t"],how="left",validate="m:1")


def campaigns(db):
    return db.execute("""SELECT a.*,e t,
        (SELECT count(*) FROM visits v WHERE v.h=a.h AND d BETWEEN s AND e) during,
        (SELECT count(*) FROM visits v WHERE v.h=a.h AND d BETWEEN s-duration AND s-1) before_days,
        (SELECT count(*) FROM assigned b WHERE a.h=b.h AND a.campaign!=b.campaign
            AND b.s<=a.e AND b.e>=a.s) concurrent
        FROM assigned a ORDER BY e,h,campaign""").df()


def describe_windows(db, anchors):
    rows = []
    for w in WINDOWS:
        a = outcomes(db,anchors,w)
        for name,g in a.groupby("group"):
            b = g.dropna(subset=["sustained"])
            s = b[b.sustained.eq(1)]
            rows.append([name,w,len(b),len(g)-len(b),b.h.nunique(),b.days.gt(0).mean(),
                         b.days.ge(2).mean(),b.sustained.mean(),b.relapse.mean(),
                         len(s),s.adjusted.gt(0).mean(),s.plain.gt(0).mean(),
                         s.entirely_plain.gt(0).mean(),s.future_share.mean()])
    return pd.DataFrame(rows,columns=["group","days","complete","censored","homes","any_return",
        "two_visits","both_halves","quiet28","sustained_n","any_adj","any_plain",
        "plain_day","mean_share"])


def campaign_profile(db,c):
    a = outcomes(db,c,56).dropna(subset=["sustained"]).copy()
    a["before28"] = a.before_days*28/a.duration
    a["during28"] = a.during*28/a.duration
    a["after28"] = a.days/2
    a["other"] = a.concurrent>0
    return a.groupby(["kind","group"]).agg(n=("h","size"),homes=("h","nunique"),
        overlap=("other","mean"),before=("before28","mean"),during=("during28","mean"),
        after=("after28","mean"),sustained=("sustained","mean")).reset_index()


def category_history(db,anchors):
    """Prior category mix, including the dominant category for descriptive matching."""
    keys = anchors[["h","t"]].drop_duplicates()
    return db.execute("""WITH base AS (
        SELECT k.h,t,dept,cat,count(*) n,count(distinct d) AS days,
            avg(adj::INT) share,avg(coupon::INT) coupon_share,sum(sales) sales,
            avg(adj::INT) FILTER(WHERE d>=t-56)-avg(adj::INT) FILTER(WHERE d<t-56) delta,
            count(distinct d) FILTER(WHERE NOT adj AND d>=t-56) -
            count(distinct d) FILTER(WHERE NOT adj AND d<t-56) plain_change
        FROM keys k JOIN l ON k.h=l.h AND d BETWEEN t-112 AND t-1
        GROUP BY k.h,t,dept,cat)
        SELECT *,row_number() OVER(PARTITION BY h,t ORDER BY n DESC,dept,cat) pos
        FROM base ORDER BY h,t,pos""").df()


def category_summary(cats):
    z = cats[cats.days>=3].copy()
    z["high"] = z.share.ge(.6)
    z["rising"] = z.delta.ge(.1).where(z.delta.notna()).astype(float)
    return z.groupby(["dept","cat"]).agg(rows=("h","size"),homes=("h","nunique"),
        adjusted=("share","mean"),high=("high","mean"),coupon=("coupon_share","mean"),
        comparable=("delta","count"),rising=("rising","mean"),
        plain_change=("plain_change","mean"),sales=("sales","median")).nlargest(10,"rows").reset_index()


def strata(a,contrast,controls):
    """Weight by relative stratum size on common support. Descriptive only."""
    rows = []
    for key,g in a.groupby(controls,observed=True,dropna=False):
        left,right = g[~g[contrast]],g[g[contrast]]
        if min(len(left),len(right))>=5:
            rows.append([len(g),left.sustained.mean(),right.sustained.mean()])
    if not rows:
        return [0,0,np.nan,np.nan]
    v = np.array(rows)
    return [len(v),int(v[:,0].sum()),*np.average(v[:,1:],weights=v[:,0],axis=0)]


def contrasts(a,cats):
    a = a.dropna(subset=["sustained","share"]).merge(
        cats.loc[cats.pos.eq(1),["h","t","dept","cat"]],on=["h","t"],validate="1:1")
    a["activity"] = pd.cut(a.freq,[0,2,5,1000])
    a["value"] = a.value112.ge(100)
    a["assigned"] = a.campaigns.gt(0)
    a["high"] = a.share.ge(.6)
    a["adjusted"] = a.anchor_share.gt(0)
    a["period"] = a.t.ge(336)
    rows = []
    for name in ["high","adjusted"]:
        for control in [["activity"],["activity","value","assigned","period"],
                        ["activity","value","assigned","period","dept","cat"]]:
            rows.append([name," + ".join(control),*strata(a,name,control)])
    return pd.DataFrame(rows,columns=["contrast","strata","groups","rows","low","high"])


def reliance(z):
    z = z.dropna(subset=["sustained","share"]).copy()
    rules = {"share ≥40%":z.share>=.4,"share ≥60%":z.share>=.6,"share ≥80%":z.share>=.8,
             "any coupon line":z.coupon_share>0,"any redemption":z.redemptions>0,
             "all-adjusted days ≥half":z.fully_days*2>=z.freq,
             "any-adjusted days ≥half":z.adjusted_days*2>=z.freq,
             "share rising ≥10pp":z.shift_share.ge(.1).where(z.shift_share.notna()),
             "fewer plain days":z.plain_change<0}
    rows = []
    for name,flag in rules.items():
        for state,g in z.groupby(flag):
            rows.append([name,state,len(g),g.h.nunique(),g.freq.mean(),g.value112.median(),
                         g.share.mean(),g.plain_change.mean(),g.sustained.mean(),g.relapse.mean()])
    return pd.DataFrame(rows,columns=["definition","present","n","homes","freq","sales",
                                      "share","plain_change","sustained","quiet28"])


def personal(z):
    a = z[(z.gaps>=5)&z.sustained.notna()].copy()
    a["late_return"] = a.silence-1 >= np.ceil(3*a.typical).clip(28,90)
    a["pace_met"] = a.days>=np.ceil(56/a.typical)
    a["another"] = a.past_lapses>0
    return a.groupby(["late_return","another"]).agg(n=("h","size"),homes=("h","nunique"),
        median_gap=("typical","median"),sustained=("sustained","mean"),
        pace_met=("pace_met","mean"),relapse=("relapse","mean")).reset_index()

BASE = ["freq","recent","recency","gaps","typical","past_lapses","value112",
        "line_count","variety","anchor_lines"]
EXTRA = ["share","coupon_share","retail_share","plain_days","fully_days","plain_change",
         "shift_share","redemptions","campaigns","anchor_share","anchor_coupon"]
MODELS = {"Frequency":["freq"],"Recency":["recency"],"Share":["share"],
          "History":BASE,"History+adjustments":BASE+EXTRA}


def score(z,start,stop):
    """Predict both-half shopping from the end of the reactivation day."""
    if (start,stop) not in FOLDS or not z.t.between(113,END).all():
        raise ValueError("Development folds only")
    train = z[z.t+56<start]
    valid = z[z.t.between(start,stop)]
    if train.sustained.isna().any() or train.sustained.nunique()!=2:
        raise ValueError("Incomplete training labels")
    p = pd.DataFrame(index=valid.index)
    p["Prior"] = train.sustained.mean()
    for name,fields in MODELS.items():
        a = train[fields].astype(float)
        b = valid[fields].astype(float)
        med = a.median().dropna()
        missing = med.index[a[med.index].isna().any()]
        def transform(rows):
            return pd.concat([np.arcsinh(rows[med.index].fillna(med)),
                              rows[missing].isna().astype(int).add_suffix("_unknown")],axis=1)
        model = make_pipeline(StandardScaler(), LogisticRegression(C=.1,max_iter=1000))
        model.fit(transform(a),train.sustained)
        p[name] = model.predict_proba(transform(b))[:,1]
    return p


def quality(y,p):
    rel = reliability(y,p)
    return dict(n=len(y),rate=y.mean(),estimate=p.mean(),
        AP=average_precision_score(y,p) if y.nunique()==2 else np.nan,
        ROC=roc_auc_score(y,p) if y.nunique()==2 else np.nan,
        Brier=brier_score_loss(y,p),loss=log_loss(y,p,labels=[0,1]),
        ECE=np.average(abs(rel.observed-rel.predicted),weights=rel.n))


@threadpool_limits.wrap(limits=1)
def experiment(z):
    rows,all_scores = [],[]
    for start,stop in FOLDS:
        p = score(z,start,stop)
        y = z.loc[p.index,"sustained"]
        for method in p:
            rows.append(dict(start=start,stop=stop,train=int((z.t+56<start).sum()),
                             method=method,**quality(y,p[method])))
        all_scores.append(p)
    pred = pd.concat(all_scores,verify_integrity=True)
    return pd.DataFrame(rows),pred


def segments(z,p):
    g = z.loc[p.index]
    rows = []
    for name,labels in {
        "support":pd.cut(g.freq,[-1,1,4,112],labels=["0–1","2–4","5+"]),
        "anchor":g.group,"repeat":g.past_lapses.gt(0),
        "value":g.value112.ge(100).where(g.value112.notna(),"unknown")
    }.items():
        for label,a in g.groupby(labels,observed=True):
            rows.append(dict(segment=name,band=label,**quality(a.sustained,p.loc[a.index,"History"])))
    return pd.DataFrame(rows)


def bootstrap(z,p,draws=1000):
    """Paired household resampling with weighted AP at the end of each tied group."""
    g = z.loc[p.index]
    idx,homes = pd.factorize(g.h)
    y = g.sustained.to_numpy()
    rng = np.random.default_rng(42)
    w = rng.multinomial(len(homes),np.full(len(homes),1/len(homes)),draws)[:,idx]
    results = {}
    for name in p:
        prob = p[name].to_numpy()
        order = np.argsort(-prob)
        ends = np.r_[np.flatnonzero(np.diff(prob[order])),len(order)-1]
        hit = (w[:,order]*y[order]).cumsum(axis=1)[:,ends]
        mass = w[:,order].cumsum(axis=1)[:,ends]
        ap = (hit/np.maximum(1,mass)*np.diff(hit,axis=1,prepend=0)).sum(axis=1)/hit[:,-1]
        brier = w @ ((prob-y)**2)/w.sum(axis=1)
        results[name] = np.array([ap,brier])
    rows = []
    for name,v in results.items():
        limits = np.quantile(np.vstack([v,v-results["History"]]),[.025,.975],axis=1)
        rows.append([name,*limits.T.flatten()])
    return pd.DataFrame(rows,columns=["model","APlo","APhi","Blo","Bhi",
                                      "deltaAPlo","deltaAPhi","deltaBlo","deltaBhi"])


def snapshot(db):
    """Align the historical signal and earlier phase scores at the same cutoff."""
    cuts = ",".join(map(str,CUTS[1:]))
    anchors = db.execute(f"""SELECT DISTINCT h,t FROM visits CROSS JOIN
        (SELECT unnest([{cuts}]) t) WHERE d BETWEEN t-27 AND t AND gap>=29""").df()
    # Shift the exclusive history boundary to include the entire decision date.
    a = history(db,anchors.assign(t=anchors.t+1))
    a["t"] -= 1
    return outcomes(db,a,56)


def save_forecasts(product,category):
    """Validate the Phase 8 routing against its aggregate, retain no outcomes."""
    chosen = hierarchy(product,category)
    check = pd.read_csv("data/phase8/fallback.csv").query("minimum==5").set_index("level")
    if len(chosen)!=9581 or chosen.duplicated(["h","cut"]).any():
        raise ValueError("Phase 8 keys")
    for label,g in chosen.groupby("level"):
        if len(g)!=check.loc[label,"count"] or (label!="Abstain" and
                not np.isclose(g.prob.mean(),check.loc[label,"estimate"])):
            raise ValueError("Phase 8 score mismatch")
    ROOT.mkdir(exist_ok=True,parents=True)
    chosen[["h","cut","dept","cat","prob","level","cv","elapsed","median_gap"]].to_csv(ROOT/"routes.csv",index=False)


def previous():
    """Read saved out-of-time routes. Fresh checkouts can replay Phase 8 unchanged."""
    if not (ROOT/"routes.csv").exists():
        with rp.connect() as db:
            save_forecasts(*(rp.predict(rp.build(db,level)) for level in rp.GRAINS))
    z = pd.read_csv(ROOT/"routes.csv")
    if len(z)!=9581 or set(z.cut)!=set(CUTS[1:]) or z.duplicated(["h","cut"]).any():
        raise ValueError("Invalid route cache")
    return z


def overlays(a,chosen):
    # The Phase 8 interface expects a wait. No future timing is supplied or retained.
    info = integration(chosen.assign(wait_days=np.nan)).rename(columns={"cut":"t"})
    return a.merge(info[["h","t","Forest","Logistic","high_Forest","high_Logistic",
                         "level","prob","state"]],on=["h","t"],validate="1:1")


def overlay_summary(a):
    rows = []
    for name,key in {"overall":a.high_Forest,
                     "category":a.high_Logistic.fillna("unmatched"),
                     "replenishment":a.level,"timing state":a.state,
                     "prior value":a.value112.ge(100),
                     "support":a.freq.ge(5),
                     "reliance":a.share.ge(.6)}.items():
        for band,b in a.groupby(key):
            rows.append([name,band,len(b),b.h.nunique(),b.share.mean(),b.freq.mean(),
                         b.Forest.mean(),b.Logistic.count(),b.Logistic.mean(),
                         b.prob.mean(),b.sustained.mean(),b.relapse.mean()])
    return pd.DataFrame(rows,columns=["group","band","n","homes","share","days","risk",
        "matched","conditional","repeat14","sustained","relapse"])


def cohorts(db):
    x = history(db,episodes(db))
    x["group"] = np.select([x.anchor_coupon,x.anchor_share>0],["Coupon","Retail"],default="Plain")
    c = campaigns(db)
    c["group"] = np.where(c.uses>0,"Redeemed","Assigned only")
    return x,c,outcomes(db,x,56)


def cases(db,z,c):
    """Illustrations deliberately chosen by pattern and observed follow-up."""
    rows = []
    for name,mask in [
        ("Coupon at return",z.anchor_coupon & z.sustained.eq(1)),
        ("Temporary",z.relapse.eq(1)&z.days.eq(0)),
        ("High share",(z.freq>=5)&(z.share>=.8)&z.sustained.eq(1)),
        ("Few adjustments",z.sustained.eq(1)&(z.future_share<=.2)&(z.days>=3)),
        ("Sparse",z.freq.eq(1)&z.sustained.notna())]:
        candidates = z[mask].sort_values(["value112","h","t"])
        r = candidates.iloc[len(candidates)//2]
        rows.append([name,r.t,r.silence-1,r.freq,r.share,r.anchor_share,r.days,
                     r.future_share,r.plain,r.sustained,r.relapse])
    b = outcomes(db,c,56)
    r = b[(b.uses>0)&b.sustained.eq(1)].sort_values(["days","campaign","h"]).iloc[
        int(((b.uses>0)&b.sustained.eq(1)).sum()/2)]
    rows.append(["Campaign ended",r.t,np.nan,np.nan,np.nan,np.nan,r.days,
                 r.future_share,r.plain,r.sustained,r.relapse])
    return pd.DataFrame(rows,columns=["case","day","inactive","prior_days","prior_share",
        "anchor_share","next_days","next_share","plain_days","both","quiet28"])


def campaign_follow(db,c):
    """Retrospective only. Even a negative overlap check cannot certify withdrawal."""
    periods = db.execute("""SELECT DISTINCT h,e t FROM assigned WHERE e<=504""").df()
    seen = db.execute("""SELECT h,t,
        EXISTS(SELECT 1 FROM assigned b WHERE b.h=p.h AND b.e>t AND b.s<=t+56) later_assignment,
        EXISTS(SELECT 1 FROM red b WHERE b.h=p.h AND b.d BETWEEN t+1 AND t+56) later_redemption
        FROM periods p""").df()
    z = outcomes(db,c,56).merge(seen,on=["h","t"])
    z["any_adjusted"] = z.adjusted.gt(0)
    z["any_plain"] = z.plain.gt(0)
    return z.groupby(["group","later_assignment"]).agg(n=("h","size"),
        redemption=("later_redemption","mean"),adjusted=("any_adjusted","mean"),
        plain=("any_plain","mean"),sustained=("sustained","mean")).reset_index()


def campaign_calendar(db):
    """Deduplicate assignment days. Historical descriptions, never predictors."""
    return db.execute("""WITH calendar AS (SELECT DISTINCT h,unnest(range(s,e+1)) d
        FROM assigned), population AS (SELECT DISTINCT h FROM assigned),
        panel AS (SELECT h,d FROM population CROSS JOIN range(224,561) dates(d)),
        totals AS (SELECT h,c.d IS NOT NULL inside_window,count(*) exposure_days,
        count(v.d) visits,sum(coalesce(v.sales,0)) sales,
        countif(v.n>v.a) plain_days FROM panel p
        LEFT JOIN calendar c USING(h,d) LEFT JOIN visits v USING(h,d) GROUP BY ALL)
        SELECT inside_window,count(*) homes,sum(exposure_days) AS calendar_days,
        sum(visits)*28/sum(exposure_days) visits28,sum(plain_days)*28/sum(exposure_days) plain28,
        sum(sales)*28/sum(exposure_days) sales28 FROM totals GROUP BY ALL ORDER BY inside_window""").df()


def trajectories(db,anchors):
    """Same complete 84-day cohort for all six non-overlapping bins."""
    keys = anchors.loc[anchors.t<=476,["h","t","group"]].reset_index(drop=True)
    keys["event_id"] = keys.index
    return db.execute("""WITH b AS (SELECT event_id,k."group" kind,i*14 stop_day,
        count(d) n,coalesce(countif(v.a<v.n),0) plain_n,coalesce(countif(v.a>0),0) adj_n
        FROM keys k CROSS JOIN range(1,7) bins(i)
        LEFT JOIN visits v ON k.h=v.h AND v.d BETWEEN k.t+(i-1)*14+1 AND k.t+i*14
        GROUP BY ALL)
        SELECT kind,stop_day,count(*) events,avg((n>0)::INT) active,
        avg((plain_n>0)::INT) with_plain,avg((adj_n>0)::INT) with_adjustment
        FROM b GROUP BY ALL ORDER BY kind,stop_day""").df()


def plot(events,assigned,z,p):
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(1,3,figsize=(14,4),layout="constrained")
    for ax,frame,title in zip(axes,[events,assigned],["After reactivation","After campaign end"]):
        for (label,g),color in zip(frame.groupby("kind"),["#0369a1","#d97706","#047857"]):
            ax.plot(g.stop_day,g.active,"o-",label=label,color=color)
            ax.plot(g.stop_day,g.with_plain,"--",color=color)
        ax.set(title=title,xlabel="End of 14-day block",ylabel="Fraction with a visit",
               xticks=range(14,85,14),ylim=(0,1))
        ax.legend(fontsize=8)
    ax = axes[2]
    for name,color in zip(["Frequency","History","History+adjustments"],["#0369a1","#d97706","#047857"]):
        rel = reliability(z.loc[p.index,"sustained"],p[name])
        ax.plot(rel.predicted,rel.observed,"o-",label=name,color=color)
    ax.plot([0,1],[0,1],"--",color="gray")
    ax.set(title="Out-of-time calibration",xlabel="Forecast probability",ylabel="Observed fraction")
    ax.legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=.2)
    return fig


def rules(z,p):
    """Fixed descriptive screens evaluated on the same held-out decisions."""
    a = z.loc[p.index]
    rows = []
    for label,flag in {"≥5 previous visits":a.freq>=5,
                       "≤42 elapsed days":a.recency<=42,
                       "prior share ≥60%":a.share.ge(.6).where(a.share.notna()),
                       "adjusted return":a.anchor_share.gt(0)}.items():
        available = a[flag.notna()]
        chosen = a[flag.eq(True)]
        rows.append([label,len(available),len(chosen),chosen.sustained.mean(),
                     chosen.sustained.sum()/available.sustained.sum()])
    return pd.DataFrame(rows,columns=["rule","assessed","flagged","precision","recall"])


def strict(z):
    a = z.dropna(subset=["sustained"]).copy()
    a["no_return"] = a.days.eq(0)
    a["strict"] = a.sustained.eq(1)&a.relapse.eq(0)
    a["both_and_lapse"] = a.sustained.eq(1)&a.relapse.eq(1)
    a["repeat"] = a.episode.gt(1)
    return a.groupby(["group","repeat"]).agg(n=("h","size"),homes=("h","nunique"),
        no_return=("no_return","mean"),sustained=("sustained","mean"),
        both_and_lapse=("both_and_lapse","mean"),strict=("strict","mean")).reset_index()
