"""Phase 3 descriptive analyses. All study outcomes stop at day 560."""
from pathlib import Path
import json
import duckdb
import pandas as pd
import numpy as np
import audit

END = 560
FIXED = (14, 28, 42, 56, 90)
EXTRA = "commodity_desc IN ('CANDY - CHECKLANE','CANDY - PACKAGED','BABY FOODS')"
GROCERY = "activity='grocery'"
RULES = {
    "All records": "true",
    "Store units": "quantity>0",
    "Store sales": "sales_value>0",
    "Grocery records": GROCERY,
    "Grocery units": GROCERY+" AND quantity>0",
    "Grocery sales": GROCERY+" AND sales_value>0",
    "Grocery paid units": GROCERY+" AND quantity>0 AND sales_value>0",
    "Expanded units": f"({GROCERY} OR (department='DRUG GM' AND {EXTRA})) AND quantity>0",
}


def connect():
    from prepare import GRAINS
    root = Path("data/processed")
    manifest = json.loads((root / "manifest.json").read_text())
    archive = Path("data/raw/archive.zip")
    if not archive.is_file():
        archive = Path("thecompletejourney.zip")
    digest = audit.digest(archive)
    if digest != manifest["sha256"] or digest != "8def7216cb77b52fc0b013d4673cd1c890fc405594177bd833989d37f6dc0a86":
        raise ValueError("Archive does not match the audited release")
    db = duckdb.connect(config={"threads": 2, "memory_limit": "1GB"})
    for name, key in GRAINS.items():
        info = manifest["tables"][name]
        size = db.execute("SELECT count(*) FROM read_parquet(?)", [str(root / f"{name}.parquet")]).fetchone()[0]
        if size != info["rows"] or key != info["grain"]:
            raise ValueError(f"Check prepared table {name}")
    db.execute(f"""CREATE VIEW dev AS SELECT household_key h, basket_id, day d, product_id,
        department,commodity_desc,activity,quantity,sales_value,possible_free,
        has_coupon,has_match,has_retail,retail_disc,coupon_disc,coupon_match_disc
        FROM 'data/processed/lines.parquet' WHERE day BETWEEN 1 AND {END}""")
    db.execute(f"""CREATE TABLE g AS FROM dev WHERE {RULES['Grocery units']}""")
    db.execute("""CREATE TABLE visits AS SELECT h,d,sum(sales_value)::DOUBLE spend,
        count(distinct basket_id) baskets, count(*) items,
        bool_or(has_coupon OR has_retail OR has_match) discounted
        FROM g GROUP BY h,d""")
    db.execute("""CREATE TABLE gaps AS SELECT *, d-lag(d) OVER w gap,
        lead(d) OVER w - d next_gap FROM visits WINDOW w AS (PARTITION BY h ORDER BY d)""")
    return db


def definitions(db):
    rows = []
    for name, condition in RULES.items():
        rows.append([name, *db.execute(f"""WITH days AS (
            SELECT h,d,count(distinct basket_id) n FROM dev WHERE {condition} GROUP BY h,d),
            intervals AS (SELECT *,d-lag(d) OVER (PARTITION BY h ORDER BY d) gap FROM days)
            SELECT count(distinct h),sum(n),count(*),median(gap),quantile_disc(gap,.9),
            round(100*avg((gap>28)::INT),2),
            (SELECT count(*) FROM (SELECT h,d FROM days EXCEPT SELECT h,d FROM visits)),
            (SELECT count(*) FROM (SELECT h,d FROM visits EXCEPT SELECT h,d FROM days))
            FROM intervals""").fetchone()])
    return pd.DataFrame(rows, columns=["rule","homes","baskets","days","gap50","gap90",
                                      "gap>28 %","added days","lost days"])


def eligibility(db):
    return db.execute("""WITH snapshots AS (
        SELECT cut,h,min(d) first_day,countif(d>cut-112) n,
        count(distinct floor((cut-d)/28)) FILTER (WHERE d>cut-112) blocks
        FROM visits CROSS JOIN (VALUES (280),(364),(448)) t(cut) WHERE d<=cut GROUP BY cut,h),
        future AS (SELECT cut,h,count(*) n FROM visits CROSS JOIN (VALUES (280),(364),(448)) t(cut)
        WHERE d>cut AND d<=cut+56 GROUP BY cut,h)
        SELECT s.cut, count(*) seen,countif(first_day>cut-111) short_history,
        rule,countif(ok) eligible,round(100*countif(ok AND f.n IS NOT NULL)/countif(ok),1) return56_pct
        FROM snapshots s LEFT JOIN future f USING(cut,h),
        LATERAL (VALUES ('4 days',s.n>=4),('8 days',s.n>=8),
          ('8 days, 3 blocks',s.n>=8 AND blocks>=3),
          ('16 days',s.n>=16)) r(rule,meets),
        LATERAL (SELECT meets AND first_day<=cut-111 AS ok)
        GROUP BY s.cut,rule ORDER BY s.cut,rule""").df()


def anchors(db):
    return db.execute(f"""WITH history AS (
        SELECT h,d,next_gap,count(gap) OVER w n, median(gap) OVER w typical,
        quantile_disc(gap,.9) OVER w p90, stddev_samp(gap) OVER w / avg(gap) OVER w cv
        FROM gaps WHERE d<={END}-90-56
        WINDOW w AS (PARTITION BY h ORDER BY d ROWS UNBOUNDED PRECEDING))
        SELECT * FROM history WHERE d>=113 ORDER BY h,d""").df()


def cluster_interval(events, seed=42):
    """Resample whole households to retain dependence among their spells."""
    counts = events.groupby("h").back.agg(["sum", "size"]).to_numpy(dtype=float)
    if not len(counts):
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(10):
        sample = rng.integers(len(counts), size=(100,len(counts)))
        totals = counts[sample].sum(axis=1)
        draws.extend(totals[:,0]/totals[:,1])
    return np.percentile(draws,[2.5,97.5])*100


def returns(frame, intervals=True):
    """One crossing per spell. Restrict anchors upstream to full common follow-up."""
    if frame.d.max() > END - max(FIXED) - 56:
        raise ValueError("Incomplete follow-up")
    a = frame.loc[frame.n >= 5]
    rules = {str(t): t for t in FIXED}
    rules.update({"2× median": (2*a.typical).clip(1,90), "Prior P90": a.p90.clip(1,90), "3× median, floor 28": (3*a.typical).clip(28,90)})
    results = []
    for name, threshold in rules.items():
        remaining = a.next_gap.astype(float).fillna(np.inf) - threshold
        crossed = remaining[remaining > 0]
        by_home = (crossed<=56).groupby(a.h).mean()
        events = pd.DataFrame({"h": a.loc[crossed.index,"h"], "back": crossed<=56})
        limits = cluster_interval(events) if intervals else ()
        results.append([name, float(np.median(threshold)),len(crossed),len(by_home),
                        100*len(crossed)/len(a),100*(crossed<=28).mean(),
                        100*(crossed<=56).mean(),100*by_home.mean(),*limits])
    return pd.DataFrame(results, columns=["rule","median limit","spells","homes","cross %",
                                         "back28 %","back56 %","home56 %"] + (["low","high"] if intervals else [])).round(2)


def reliability(frame):
    a = frame.copy()
    a["history"] = np.select([a.n<5,a.n<15],["0–4","5–14"], default="15+")
    a["variability"] = np.where(a.n<5,"insufficient",np.where(a.cv.fillna(0)>=1,"CV ≥1","CV <1"))
    a["cross"] = a.next_gap.astype(float).fillna(np.inf)>28
    a["return56"] = a.next_gap.astype(float).fillna(np.inf).le(84).where(a.cross)
    return a.groupby(["history","variability"]).agg(anchors=("h","size"),homes=("h","nunique"),
            crossed=("cross","sum"),back56=("return56","mean")).round(3).reset_index()


BEHAVIOUR = {
"Activity scope": """SELECT activity,count(*) AS lines,count(distinct h) homes,
    count(distinct basket_id) baskets,round(sum(sales_value),2) sales,
    countif(possible_free) possible_free FROM dev GROUP BY ALL ORDER BY lines DESC""",
"Ambiguous merchandise": """SELECT department,commodity_desc,count(*) n FROM dev
    WHERE activity='ambiguous' GROUP BY ALL ORDER BY n DESC LIMIT 10""",
"Zero-total baskets": """WITH b AS (SELECT basket_id,sum(sales_value) s,sum(quantity) q,
    bool_or(possible_free) free_item FROM dev GROUP BY basket_id)
    SELECT count(*) zero_baskets,countif(q>0) with_units,countif(free_item) with_possible_free
    FROM b WHERE s=0""",
"Household percentiles": """WITH summary AS (SELECT h,count(*) visit_days,sum(baskets) baskets,
    560-max(d) recency,sum(spend) sales, sum(spend)/sum(baskets) sale_per_basket,
    sum(items)/sum(baskets) lines_per_basket,median(gap) typical,
    stddev_samp(gap)/avg(gap) cv FROM gaps GROUP BY h)
    SELECT metric,count(*) homes,round(quantile_cont(value,.1),2) p10,
        round(median(value),2) p50,round(quantile_cont(value,.9),2) p90
    FROM (UNPIVOT summary ON COLUMNS(* EXCLUDE(h)) INTO NAME metric VALUE value)
    GROUP BY metric ORDER BY metric""",
"Matched periods": """WITH paired AS (SELECT h,countif(d BETWEEN 337 AND 448) earlier,
    countif(d>448) later,sum(if(d BETWEEN 337 AND 448,spend,0)) s1,
    sum(if(d>448,spend,0)) s2 FROM visits GROUP BY h HAVING min(d)<=336)
    SELECT count(*) homes,round(avg(earlier),2) days1,round(avg(later),2) days2,
    round(avg(s1),2) sales1,round(avg(s2),2) sales2,countif(later<earlier) fewer_days,
    countif(later<earlier AND s2<s1) both_down,countif(later=0) no_later,
    round(corr(earlier,later),3) day_corr,round(corr(s1,s2),3) sales_corr FROM paired""",
"Study weekday": """SELECT (d-1)%7+1 AS position,count(*) visits,
    round(avg(spend),2) mean_daily_basket_total FROM visits GROUP BY ALL ORDER BY position""",
"Year-offset comparison": """WITH cohort AS (SELECT h FROM visits GROUP BY h HAVING min(d)<=112),
    series AS (SELECT (d-113)//28 block_id,count(*) visits,round(sum(spend),2) sales
    FROM visits JOIN cohort USING(h) WHERE d>=113 GROUP BY ALL)
    SELECT a.block_id*28+113 first_start,b.block_id*28+113 second_start,
    a.visits v1,b.visits v2,a.sales s1,b.sales s2 FROM series a JOIN series b
    ON b.block_id=a.block_id+13 ORDER BY first_start""",
}


def repetition(db):
    """Pair-level summaries before day 449, retaining one-off pairs."""
    rows = []
    for label, key in [("Product","product_id"),("Category","department,commodity_desc")]:
        rows.append([label,*db.execute(f"""WITH days AS (
            SELECT DISTINCT h,{key},d FROM g WHERE d<=448),
            delays AS (SELECT *, d-lag(d) OVER(PARTITION BY h,{key} ORDER BY d) gap FROM days),
            pairs AS (SELECT h,{key},count(gap) n,median(gap) typical,
                stddev_samp(gap)/avg(gap) cv FROM delays GROUP BY ALL)
            SELECT count(*),countif(n>=2),countif(n>=5),countif(n>=5 AND cv<=.5),
                median(typical) FILTER(WHERE n>=5),round(median(cv) FILTER(WHERE n>=5),3)
            FROM pairs""").fetchone()])
    return pd.DataFrame(rows,columns=["grain","pairs","2+ gaps","5+ gaps","5+ & CV≤0.5",
                                      "median days (5+)","median CV (5+)"])


CATEGORIES = {
"Category continuity": """WITH dates AS (
    SELECT h,department,commodity_desc,d,sum(sales_value) spend FROM g GROUP BY ALL),
prior AS (SELECT *, d-lag(d) OVER(PARTITION BY h,department,commodity_desc ORDER BY d) gap
    FROM dates WHERE d<=448),
base AS (SELECT h,department,commodity_desc,max(d) last_d,count(gap) n,
    quantile_disc(gap,.9) p90,countif(d>336) freq,sum(if(d>336,spend,0)) sales
    FROM prior GROUP BY ALL HAVING freq>=3),
later AS (SELECT h,department,commodity_desc,count(*) f2,sum(spend) s2
    FROM dates WHERE d>448 GROUP BY ALL),
active AS (SELECT h,count(*) trips,max(d) last_trip FROM visits WHERE d>448 GROUP BY h)
SELECT CASE WHEN n<5 THEN 'sparse' WHEN p90>56 THEN 'long P90' ELSE 'short P90' END cadence,
    count(*) pairs,countif(coalesce(f2,0)<freq AND coalesce(s2,0)<sales) both_down,
    countif(f2 IS NULL) absent,countif(f2 IS NULL AND trips>=4) still_shopping,
    countif(f2 IS NULL AND trips>=4 AND n>=5 AND last_trip-last_d>2*p90) beyond_twice_p90
FROM base LEFT JOIN later USING(h,department,commodity_desc)
LEFT JOIN active USING(h) GROUP BY ALL ORDER BY cadence""",
"Category seasonality check": """WITH counts AS (
    SELECT commodity_desc, count(distinct (h,d)) FILTER(WHERE d BETWEEN 113 AND 196) a,
    count(distinct (h,d)) FILTER(WHERE d BETWEEN 337 AND 420) b,
    count(distinct (h,d)) FILTER(WHERE d BETWEEN 477 AND 560) c
    FROM g WHERE h IN (SELECT h FROM visits WHERE d<=112) GROUP BY ALL)
    SELECT * FROM counts WHERE least(a,c)>=100 AND b>0
    ORDER BY least(a,c)/b DESC,commodity_desc LIMIT 6""",
}

INCENTIVES = {
"Signed adjustment intensity": """SELECT has_retail,has_coupon,has_match,count(*) lines,
    count(distinct h) homes,round(avg(sales_value),2) mean_sales,
    round(avg(abs(retail_disc)),2) retail_magnitude,round(avg(abs(coupon_disc)),2) coupon_magnitude,
    round(avg(abs(coupon_match_disc)),2) match_magnitude FROM g GROUP BY ALL ORDER BY lines DESC""",
"Following a discounted visit": """SELECT discounted,count(*) starts,
    round(avg(spend),2) mean_spend,round(avg(items),2) mean_lines,
    round(100*avg(if(next_gap<=28,1,0)),1) back28_pct,
    round(100*avg(if(next_gap<=28 AND NOT next_discounted,1,0)),1) next_unadjusted28_pct
    FROM (SELECT *,lead(discounted) OVER(PARTITION BY h ORDER BY d) next_discounted FROM gaps)
    WHERE d<=532 GROUP BY ALL ORDER BY discounted""",
"Prior adjustment share": """WITH history AS (
    SELECT h,avg((has_coupon OR has_retail OR has_match)::INT) share,count(distinct d) days1,
    countif(NOT(has_coupon OR has_retail OR has_match)) clean1 FROM g WHERE d BETWEEN 337 AND 448
    GROUP BY h HAVING days1>=4),
later AS (SELECT h,count(distinct d) days2,countif(NOT(has_coupon OR has_retail OR has_match)) clean2,
    avg((has_coupon OR has_retail OR has_match)::INT) share2 FROM g WHERE d>448 GROUP BY h)
    SELECT CASE WHEN share<.4 THEN '<40%' WHEN share<.6 THEN '40–<60%' ELSE '60%+' END band,
    count(*) homes,round(avg(days1),1) prior_days,round(avg(coalesce(days2,0)),1) later_days,
    round(avg(clean1),1) prior_unadjusted,round(avg(coalesce(clean2,0)),1) later_unadjusted,
    countif(days2 IS NULL) absent,countif(share2>share AND clean2<clean1) rising_share_fewer_unadjusted
    FROM history LEFT JOIN later USING(h) GROUP BY ALL ORDER BY avg(share)""",
"Campaign reach": """SELECT count(distinct campaign) completed,count(*) assignments,
    count(distinct h) assigned_homes,countif(used) used_assignments,
    count(distinct h) FILTER(WHERE used) redeeming_homes FROM exposures""",
"Post-campaign activity": """WITH periods AS (
    SELECT e.h,campaign,used,countif(d>end_day-28 AND d<=end_day) during_end,
    countif(d>end_day AND d<=end_day+28) first28,
    countif(d>end_day+28 AND d<=end_day+56) second28,
    countif(d>end_day+28 AND d<=end_day+56 AND NOT discounted) unadjusted_late
    FROM exposures e LEFT JOIN visits USING(h) WHERE end_day<=504 GROUP BY ALL)
    SELECT used,count(*) assignments,count(distinct h) homes,
    countif(during_end>0 AND first28=0) pause,
    countif(first28>0 AND second28>0) active_both,
    countif(first28>0 AND second28>0 AND unadjusted_late>0) with_unadjusted_late
    FROM periods GROUP BY ALL ORDER BY used""",
}


def campaign_view(db):
    db.execute(f"""CREATE TEMP VIEW exposures AS
      SELECT a.household_key h,a.campaign,c.end_day,r.household_key IS NOT NULL AS used
      FROM 'data/processed/assignments.parquet' a JOIN 'data/processed/campaigns.parquet' c USING(campaign)
      LEFT JOIN (SELECT DISTINCT household_key,campaign FROM 'data/processed/redemptions.parquet'
        WHERE day<={END}) r USING(household_key,campaign) WHERE c.end_day<={END}""")


def trends(db):
    return db.execute("""SELECT (d-1)//28+1 block_no,count(*) visits,count(distinct h) homes,
       sum(spend) sales,avg(spend) spend_per_day FROM visits GROUP BY ALL ORDER BY block_no""").df()


def figures(db, rates):
    import matplotlib.pyplot as plt
    series = trends(db)
    gaps = db.sql("""SELECT gap,count(*) n FROM gaps WHERE gap IS NOT NULL GROUP BY gap ORDER BY gap""").df()
    fig, axes = plt.subplots(2,2,figsize=(12,7),layout="constrained")
    a,b,c,d = axes.ravel()
    for col, label, color in [('visits','Shopping days','#00766c'),('sales','Recorded sales','#b94e21')]:
        a.plot(series.block_no,100*series[col]/series[col].iloc[4],label=label,color=color,marker='.')
    a.set(title="Grocery activity · block 5 = 100",xlabel="28-day block",ylabel="Index")
    a.legend(frameon=False)
    b.step(gaps.gap,100*(1-gaps.n.cumsum()/gaps.n.sum()),where='post',color='#00766c')
    b.set(xlim=(0,60),title="Completed gaps only · pooled visits",xlabel="Days",ylabel="Share exceeding duration (%)")
    for col,label,color in [('back28 %','28 days','#b94e21'),('back56 %','56 days','#00766c')]:
        c.plot(FIXED,rates[col].iloc[:5],marker='o',color=color,label=label)
    c.set(title="Return after crossing · fixed rules",xlabel="Inactive days",ylabel="Spells with a return (%)",ylim=(0,100),xticks=FIXED)
    c.legend(title="Follow-up",frameon=False)
    d.barh(rates.rule,rates['cross %'],color=['#365781']*5+['#00766c']*(len(rates)-5))
    d.invert_yaxis()
    d.set(title="How often each rule triggers",xlabel="Share of common starting visits (%)")
    for ax in axes.ravel():
        ax.spines[['right','top']].set_visible(False)
        ax.grid(axis='y',alpha=.15)
    return fig


def sensitivity(db):
    """Study uncertainty from optional profile coverage, without conditioning eligibility."""
    return db.execute("""WITH hs AS (SELECT h,count(*) days_seen,median(gap) typical
        FROM gaps GROUP BY h)
        SELECT household_key IS NOT NULL profiled,count(*) homes,median(days_seen) median_days,
        median(typical) median_cadence FROM hs LEFT JOIN 'data/processed/demographics.parquet'
        ON h=household_key GROUP BY ALL ORDER BY profiled""").df()


def time_split(frame):
    periods = []
    for start,stop in [(113,263),(264,414)]:
        sub = frame[frame.d.between(start,stop)]
        rates = returns(sub, intervals=False)
        periods.append(rates.assign(start=start,end=stop)[["start","end","rule","spells","back56 %"]])
    return pd.concat(periods,ignore_index=True)


def category_chart(db):
    import matplotlib.pyplot as plt
    x = db.execute("""SELECT (d-1)//28+1 AS block_no,commodity_desc,count(distinct (h,d)) AS visits
        FROM g WHERE commodity_desc IN ('STONE FRUIT','MELONS','FRZN ICE')
        AND h IN (SELECT h FROM visits WHERE d<=112) AND d>=113 GROUP BY ALL""").df()
    fig,ax = plt.subplots(figsize=(10,3.5),layout="constrained")
    for (key,part),color in zip(x.groupby('COMMODITY_DESC'),['#405b86','#d06625','#067466']):
        part = part.sort_values('block_no')
        ax.plot(part.block_no,part.visits,label=key.title(),marker='o',color=color)
    ax.set(xlabel='28-day block',ylabel='Household shopping days',xticks=range(5,21),
           title='Selected categories · households observed by day 112')
    ax.spines[['top','right']].set_visible(False)
    ax.legend(frameon=False,ncol=3)
    return fig
