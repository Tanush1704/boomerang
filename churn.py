"""Phase 4 snapshot definitions. No model inputs or holdout outcomes are exported."""
import pandas as pd
import eda

END = 560
CUTS = tuple(range(224, 505, 56))
HORIZONS = (28, 42, 56)
PRIMARY = "Grocery units"
RULES = ("4", "4 spread", "8", "8 spread")
ALERTS = (28, 42, 56, "personal")


def snapshots(db, purchase=PRIMARY, cuts=CUTS):
    """One row per previously seen household and cutoff, including insufficient histories."""
    if not cuts or any(type(c) is not int or not 112 <= c <= END for c in cuts):
        raise ValueError("Cutoffs must be development days from 112 through 560")
    if len(set(cuts)) != len(cuts):
        raise ValueError("Duplicate cutoff")
    values = ",".join(f"({c})" for c in cuts)
    return db.execute(f"""
        WITH days AS (SELECT DISTINCT h,d FROM dev WHERE d BETWEEN 1 AND {END}
                      AND {eda.RULES[purchase]}),
        visits AS (SELECT h,d,d-lag(d) OVER (PARTITION BY h ORDER BY d) gap FROM days),
        grid AS (SELECT * FROM (VALUES {values}) t(cut)),
        history AS (
          SELECT h,cut,min(d) first_day,cut-max(d) recency,
            countif(d>cut-112) frequency,
            count(distinct (cut-d)//28) FILTER (WHERE d>cut-112) blocks,
            count(gap) gaps,median(gap) typical
          FROM visits JOIN grid ON d<=cut GROUP BY h,cut),
        outcomes AS (
          SELECT h,cut,min(d)-cut AS wait_days FROM days JOIN grid
          ON d>cut AND d<=least(cut+84,if(cut<392,392,560)) GROUP BY h,cut)
        SELECT history.*, first_day<=cut-111 AS mature,
          CASE WHEN gaps>=5 THEN least(90,greatest(28,ceil(3*typical)))::INT END AS personal,
          wait_days
        FROM history LEFT JOIN outcomes USING(h,cut)
        ORDER BY cut,h""").df()


def eligible(frame, rule):
    if rule not in RULES:
        raise ValueError(rule)
    return frame.mature & (frame.frequency >= int(rule[0])) & (frame.blocks >= (3 if "spread" in rule else 1))


def complete(cuts, days):
    """Development ends at 392 and later comparison ends at 560."""
    return ((cuts + days <= 392) | ((cuts >= 392) & (cuts + days <= END)))


def target(frame, horizon):
    """Nullable label. Censor both classes if the complete window cannot be observed."""
    if horizon not in HORIZONS:
        raise ValueError(horizon)
    return (frame.wait_days.fillna(999) > horizon).astype("boolean").mask(~complete(frame.cut, horizon))


def coverage(frame):
    rows = []
    for rule in RULES:
        for cut, part in frame.groupby("cut"):
            chosen = part[eligible(part, rule)]
            y = target(chosen, 56)
            rows.append([rule, cut, len(part), int((~part.mature).sum()), len(chosen),
                         100*len(chosen)/len(part), y.count(), y.sum(), 100*y.mean()])
    return pd.DataFrame(rows, columns=["rule","cut","seen","short","eligible","coverage_pct",
                                      "observed","absent56","pct56"]).round(2)


def summary(frame):
    rows = []
    for rule in RULES:
        selected = frame[eligible(frame,rule)]
        for horizon in HORIZONS:
            y = target(selected,horizon).dropna()
            rates = y.groupby(selected.cut).mean()*100
            rows.append([rule,horizon,selected.loc[y.index,'h'].nunique(),len(y),int(y.sum()),
                         int((~y).sum()),100*y.mean(),rates.min(),rates.max()])
    return pd.DataFrame(rows, columns=["rule","horizon","homes","rows","absent","returned",
                                      "absent_pct","min_pct","max_pct"]).round(2)


def alerts(frame, rule="4", horizon=56, common=True):
    """Compare alerts on identical rows with five completed historical gaps."""
    base = frame[eligible(frame,rule)]
    if common:
        base = base[base.personal.notna()]
    y = target(base,horizon).dropna()
    a = base.loc[y.index]
    rows = []
    for limit in (ALERTS if common else ALERTS[:-1]):
        threshold = a.personal if limit == "personal" else limit
        delay = threshold - a.recency
        active = delay<=0
        lead = delay[(~active) & y]
        rates = (100*active.groupby(a.cut).mean())
        rows.append([str(limit),len(a),int(active.sum()),100*active.mean(),rates.min(),rates.max(),
                     int(y[active].sum()),100*(~y[active]).mean() if active.any() else float("nan"),100*y[active].sum()/y.sum(),
                     len(lead),lead.median(),int((lead>horizon).sum())])
    return pd.DataFrame(rows,columns=["limit","supported","alerts","alert_pct","min_pct","max_pct",
            "absent","return_pct","share_of_absent_pct","not_yet_alerted","median_days_ahead",
            "beyond_horizon"]).round(2)


def persistence(frame, rule="4"):
    # Same cutoffs for every candidate, including the additional four weeks.
    a = frame[eligible(frame,rule) & complete(frame.cut,84)]
    rows = []
    for horizon in HORIZONS:
        y = target(a,horizon)
        back = a.wait_days[y].fillna(999)<=horizon+28
        rows.append([horizon,len(a),int(y.sum()),int(back.sum()),100*back.mean()])
    return pd.DataFrame(rows,columns=["horizon","starts","absent","later_return","later_pct"]).round(2)


def sensitivity(db, frame):
    rows = []
    def cohort(f):
        s = f[eligible(f,"4")]
        return target(s,56).set_axis(pd.MultiIndex.from_frame(s[["cut","h"]])).dropna()
    base = cohort(frame)
    for name in [PRIMARY,"Grocery sales","Grocery paid units","Expanded units","Store units"]:
        y = base if name==PRIMARY else cohort(snapshots(db,name))
        common = base.index.intersection(y.index)
        rows.append([name,len(y),int(y.sum()),100*y.mean(),len(y)-len(common),len(base)-len(common),
                     int((base.loc[common]!=y.loc[common]).sum())])
    return pd.DataFrame(rows,columns=["purchase","eligible","absent56","pct","added","lost","changed"]).round(2)


def plot(frame):
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(1,2,figsize=(11,4),layout="constrained")
    for (rule,g),color in zip(coverage(frame).groupby("rule"),["#006d69","#d66126","#344e88","#884875"]):
        for ax,field in zip(axes,["coverage_pct","pct56"]):
            ax.plot(g.cut,g[field],label=rule,marker="o",color=color)
    for ax,title in zip(axes,["Eligible share of households seen","56-day nonreturn among eligible"]):
        ax.set(title=title,xlabel="Snapshot day",ylabel="Percent",xticks=CUTS,ylim=(0,None))
        ax.spines[["right","top"]].set_visible(False)
        ax.axvline(392,color="grey",linestyle=":",zorder=0)
    axes[0].legend(ncol=2,frameon=False,loc="lower right")
    return fig


def periods(frame):
    rows = []
    for name, part in [("early", frame[frame.cut<392]), ("later", frame[frame.cut>=392])]:
        selected = part[eligible(part,"4")]
        y = target(selected,56)
        rows.append([name,len(part),len(selected),int(y.sum()),int((~y).sum()),100*y.mean()])
    return pd.DataFrame(rows,columns=["period","seen","eligible","absent","returned","pct"]).round(2)
